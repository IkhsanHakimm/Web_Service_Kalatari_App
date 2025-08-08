from flask import Blueprint, jsonify, current_app, request
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from database import get_db
from pymongo.errors import BulkWriteError, CollectionInvalid
import re

scraper_bp = Blueprint('scraper', __name__)

# Daftar nama tari (dipindahkan dari skrip asli Streamlit)
NAMA_TARI = [
    "gambyong", "bedhaya", "serimpi", "kuda lumping", "tayub",
    "lengger", "tari topeng", "bambangan cakil", "reog", "jatilan"
]

def get_article_content_and_images(url):
    """
    Mengambil teks artikel dan URL gambar utama dari sebuah URL Detik.com.
    """
    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        soup = BeautifulSoup(res.content, 'html.parser')

        # Ekstrak konten teks
        content_body_div = soup.find('div', class_='detail__body-content') or \
                           soup.find('div', class_='itp_bodycontent') or \
                           soup.body
        paragraphs = content_body_div.find_all('p') if content_body_div else []
        content_text = " ".join(p.get_text().strip() for p in paragraphs if p.get_text().strip())

        # Ekstrak gambar utama
        image_urls = []
        main_img = soup.find('figure', class_='detail__media') or soup.find('div', class_='detail__media')
        if main_img:
            img_tag = main_img.find('img')
            if img_tag:
                src = img_tag.get('src')
                if src:
                    if src.startswith('//'):
                        src = 'https:' + src
                    if src.startswith('http://') or src.startswith('https://'):
                        if not re.search(r'(pixel|ads|tracker|placeholder|blank|logo)', src, re.IGNORECASE):
                            image_urls.append(src)

        # Tambahkan gambar lain dari konten (jika belum ada)
        imgs = content_body_div.find_all('img') if content_body_div else []
        for img in imgs:
            src = img.get('src')
            if src:
                if src.startswith('//'):
                    src = 'https:' + src
                if src.startswith('http://') or src.startswith('https://'):
                    if not re.search(r'(pixel|ads|tracker|placeholder|blank|logo)', src, re.IGNORECASE):
                        if src not in image_urls:
                            image_urls.append(src)

        image_urls = image_urls[:5]
        return content_text, image_urls
    except requests.exceptions.RequestException as e:
        current_app.logger.warning(f"[Warning] Gagal ambil isi atau gambar artikel dari {url}: Kesalahan Jaringan/HTTP - {e}")
        return "", []
    except Exception as e:
        current_app.logger.warning(f"[Warning] Gagal ambil isi atau gambar artikel dari {url}: {e}")
        return "", []

@scraper_bp.route('/api/scrape_articles', methods=['GET', 'POST'])
def scrape_articles():
    """
    Endpoint untuk melakukan scraping artikel dari Detik.com
    dan menyimpannya ke MongoDB ke collection 'scrapper_artikel'.
    """
    db = get_db()
    collection = db["scrapper_artikel"]

    # Buat index unik pada field 'link'
    try:
        index_info = collection.index_information()
        if 'link_1' not in index_info or not index_info['link_1'].get('unique'):
            idx_name = collection.create_index("link", unique=True, name="link_1")
            current_app.logger.info(f"✔️ Index unik pada 'link' di 'scrapper_artikel' berhasil dibuat (name: {idx_name})")
        else:
            current_app.logger.info("✔️ Index unik pada 'link' di 'scrapper_artikel' sudah ada.")
    except CollectionInvalid as e:
        current_app.logger.warning(f"⚠️ Gagal membuat index unik pada 'link' di 'scrapper_artikel': {e}")
    except Exception as e:
        current_app.logger.error(f"❌ Kesalahan tak terduga saat membuat index: {e}")

    articles_to_insert = []
    base_url = "https://www.detik.com/tag/tarian-jawa-tengah"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}

    try:
        current_app.logger.info(f"Mulai scraping dari {base_url}")
        res = requests.get(base_url, headers=headers, timeout=15)
        res.raise_for_status()
        soup = BeautifulSoup(res.content, 'html.parser')

        articles_list_container = soup.find('div', class_='list-content')
        if not articles_list_container:
            articles_list_container = soup

        articles_html = articles_list_container.find_all('article')

        if not articles_html:
            current_app.logger.warning("Tidak ada elemen 'article' ditemukan di halaman.")
            return jsonify({"message": "Tidak ada artikel ditemukan di halaman", "scraped_count": 0}), 200

        new_articles_count = 0
        for article_elem in articles_html:
            title_el = article_elem.find('h2', class_='title')
            link_el = article_elem.find('a')
            date_el = article_elem.find('span', class_='date')
            cat_el = article_elem.find('span', class_='category')

            if not (title_el and link_el and date_el):
                current_app.logger.debug(f"Melewati artikel karena elemen tidak lengkap: {article_elem.prettify()}")
                continue

            title = title_el.text.strip()
            link = link_el['href']

            if collection.find_one({'link': link}):
                current_app.logger.info(f"Artikel sudah ada di database, dilewati: {link}")
                continue

            date = date_el.text.strip()
            category = cat_el.text.strip() if cat_el else "Unknown"

            content, image_urls = get_article_content_and_images(link)

            articles_to_insert.append({
                'source': 'Detik',
                'title': title,
                'date': date,
                'link': link,
                'category': category,
                'content': content,
                'image_urls': image_urls,
                'scraped_at': datetime.now()
            })
            new_articles_count += 1

        if articles_to_insert:
            try:
                collection.insert_many(articles_to_insert, ordered=False)
                current_app.logger.info(f"{new_articles_count} artikel baru berhasil disimpan.")
                return jsonify({
                    "message": f"{new_articles_count} artikel baru berhasil disimpan.",
                    "scraped_count": new_articles_count
                }), 200
            except BulkWriteError as bwe:
                inserted_count = bwe.details['nInserted']
                error_messages = [err['errmsg'] for err in bwe.details.get('writeErrors', []) if err['code'] != 11000]
                duplicate_errors = [err['errmsg'] for err in bwe.details.get('writeErrors', []) if err['code'] == 11000]

                if duplicate_errors:
                    current_app.logger.warning(f"Beberapa artikel gagal disimpan karena duplikasi link: {len(duplicate_errors)} artikel duplikat.")
                if error_messages:
                    current_app.logger.warning(f"BulkWriteError saat menyimpan artikel (selain duplikat): {error_messages}")

                return jsonify({
                    "message": f"Scraping selesai. {inserted_count} artikel baru disimpan. "
                               f"{len(duplicate_errors)} artikel duplikat dilewati. "
                               f"Error lainnya: {error_messages}",
                    "scraped_count": inserted_count,
                    "errors": error_messages + duplicate_errors
                }), 200
        else:
            return jsonify({"message": "Tidak ada artikel baru yang ditemukan atau disimpan.", "scraped_count": 0}), 200

    except requests.exceptions.RequestException as req_err:
        current_app.logger.error(f"Kesalahan koneksi atau HTTP saat scraping Detik: {req_err}")
        return jsonify({"error": f"Kesalahan jaringan saat scraping: {req_err}"}), 500
    except Exception as e:
        current_app.logger.error(f"Kesalahan tak terduga saat scraping Detik: {e}", exc_info=True)
        return jsonify({"error": f"Terjadi kesalahan internal saat scraping: {e}"}), 500

@scraper_bp.route('/api/articles', methods=['GET'])
def get_articles():
    """
    Endpoint untuk mendapatkan daftar artikel yang sudah di-scrape dari MongoDB
    dari collection 'scrapper_artikel'.
    Mendukung paginasi dan filter pencarian.
    """
    db = get_db()
    collection = db["scrapper_artikel"]

    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)
    search_query = request.args.get('search', type=str)

    skip = (page - 1) * limit

    query_filter = {}
    if search_query:
        query_filter['$or'] = [
            {'title': {'$regex': search_query, '$options': 'i'}},
            {'content': {'$regex': search_query, '$options': 'i'}}
        ]

    try:
        articles_cursor = collection.find(query_filter).sort('scraped_at', -1).skip(skip).limit(limit)
        articles = []
        for art in articles_cursor:
            art['_id'] = str(art['_id'])
            if 'scraped_at' in art and isinstance(art['scraped_at'], datetime):
                art['scraped_at'] = art['scraped_at'].isoformat()
            articles.append(art)

        total_articles = collection.count_documents(query_filter)

        return jsonify({
            "articles": articles,
            "total": total_articles,
            "page": page,
            "limit": limit
        }), 200
    except Exception as e:
        current_app.logger.error(f"Gagal mengambil artikel dari MongoDB: {e}")
        return jsonify({"error": "Gagal mengambil artikel", "details": str(e)}), 500
@scraper_bp.route('/api/visualization/tari_frequency', methods=['GET'])
def visualize_tari_frequency_api():
    """
    Endpoint untuk mendapatkan data frekuensi penyebutan nama tari
    dari artikel di collection 'scrapper_artikel'.
    Mengembalikan data dalam format JSON.
    """
    db = get_db()
    collection = db["scrapper_artikel"] # <-- GUNAKAN NAMA COLLECTION 'scrapper_artikel'
    
    try:
        data = list(collection.find({}, {'content': 1})) 
        if not data:
            return jsonify({"message": "Tidak ada data untuk visualisasi frekuensi.", "data": {}}), 200
        
        freq = {t: 0 for t in NAMA_TARI}
        for doc in data:
            content = doc.get('content', '')
            if content:
                lower_content = content.lower()
                for t in NAMA_TARI:
                    freq[t] += lower_content.count(t.lower())
        
        sorted_freq = dict(sorted(freq.items(), key=lambda item: item[1], reverse=True))
        
        return jsonify({"data": sorted_freq}), 200
    except Exception as e:
        current_app.logger.error(f"Gagal menghasilkan data frekuensi tari: {e}")
        return jsonify({"error": "Gagal menghasilkan data frekuensi tari", "details": str(e)}), 500

@scraper_bp.route('/api/visualization/category_distribution', methods=['GET'])
def visualize_category_distribution_api():
    """
    Endpoint untuk mendapatkan data distribusi artikel per kategori
    dari collection 'scrapper_artikel'.
    Menggunakan agregasi MongoDB untuk efisiensi.
    """
    db = get_db()
    collection = db["scrapper_artikel"] # <-- GUNAKAN NAMA COLLECTION 'scrapper_artikel'
    
    try:
        pipeline = [
            {"$group": {"_id": "$category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]
        
        category_counts = list(collection.aggregate(pipeline))
        
        distribution = {item['_id']: item['count'] for item in category_counts}
        
        if not distribution:
            return jsonify({"message": "Tidak ada data untuk visualisasi kategori.", "data": {}}), 200
            
        return jsonify({"data": distribution}), 200
    except Exception as e:
        current_app.logger.error(f"Gagal menghasilkan data distribusi kategori: {e}")
        return jsonify({"error": "Gagal menghasilkan data distribusi kategori", "details": str(e)}), 500

@scraper_bp.route('/api/visualization/scraping_trend', methods=['GET'])
def visualize_scraping_trend_api():
    """
    Endpoint untuk mendapatkan data tren jumlah artikel dari waktu ke waktu
    dari collection 'scrapper_artikel'.
    Menggunakan agregasi MongoDB untuk mengelompokkan berdasarkan tanggal scraping.
    """
    db = get_db()
    collection = db["scrapper_artikel"] # <-- GUNAKAN NAMA COLLECTION 'scrapper_artikel'
    
    try:
        pipeline = [
            {"$project": {
                "date_only": {"$dateToString": {"format": "%Y-%m-%d", "date": "$scraped_at"}}
            }},
            {"$group": {"_id": "$date_only", "count": {"$sum": 1}}},
            {"$sort": {"_id": 1}}
        ]
        
        trend_data = list(collection.aggregate(pipeline))
        
        formatted_trend = [{"date": item['_id'], "count": item['count']} for item in trend_data]
        
        if not formatted_trend:
            return jsonify({"message": "Tidak ada data untuk visualisasi tren.", "data": []}), 200
            
        return jsonify({"data": formatted_trend}), 200
    except Exception as e:
        current_app.logger.error(f"Gagal menghasilkan data tren scraping: {e}")
        return jsonify({"error": "Gagal menghasilkan data tren scraping", "details": str(e)}), 500
