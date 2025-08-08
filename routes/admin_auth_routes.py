from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user, login_user, logout_user
from models.admin_model import Admin
from database import get_db
import logging
from bson import ObjectId

auth_bp = Blueprint('auth', __name__)
logger = logging.getLogger(__name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        logger.debug("User already authenticated, redirecting to dashboard")
        return redirect(url_for('dashboard.index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        logger.debug(f"Login attempt - Username: {username}")
        logger.debug(f"Raw password input: '{password}'")  # Log raw password for debugging
        
        # Print all admins in database for debugging
        db = get_db()
        all_admins = list(db.admins.find())
        logger.debug("All admins in database:")
        for admin_data in all_admins:
            admin = Admin.from_dict(admin_data)
            logger.debug(f"Username: {admin.username}, Password Hash: {admin.password}")
        
        admin_data = db.admins.find_one({'username': username})
        
        if admin_data:
            admin = Admin.from_dict(admin_data)
            logger.debug(f"Found admin in database - Username: {admin.username}, Password Hash: {admin.password}")
            # Generate test hash for comparison
            from werkzeug.security import generate_password_hash
            test_hash = generate_password_hash(password, method='scrypt')
            logger.debug(f"Test hash for input password: {test_hash}")
            
            if admin.check_password(password):
                logger.debug("Password check successful")
                if admin.is_active:
                    login_user(admin)
                    logger.info(f"Login successful for user: {admin.username}")
                    return redirect(url_for('dashboard.index'))
                else:
                    logger.warning(f"Account disabled: {admin.username}")
                    flash('Account is disabled')
            else:
                logger.warning(f"Invalid password for user: {admin.username}")
                flash('Invalid username or password')
        else:
            logger.warning(f"No user found with username: {username}")
            flash('Invalid username or password')
            
    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        logger.debug(f"Registration attempt - Username: {username}")
        logger.debug(f"Raw password input: '{password}'")  # Log raw password for debugging
        
        db = get_db()
        if db.admins.find_one({'username': username}):
            logger.warning(f"Username already exists: {username}")
            flash('Username already exists')
            return redirect(url_for('auth.register'))
        
        try:
            new_admin = Admin(username=username, password=password)
            result = db.admins.insert_one(new_admin.to_dict())
            new_admin._id = result.inserted_id
            logger.info(f"Registration successful - Username: {username}")
            
            # Verify the newly created admin
            admin_data = db.admins.find_one({'_id': result.inserted_id})
            admin = Admin.from_dict(admin_data)
            logger.debug(f"New admin in database - Username: {admin.username}, Password Hash: {admin.password}")
            
            # Test password verification immediately after registration
            if admin.check_password(password):
                logger.debug("Password verification test successful after registration")
            else:
                logger.warning("Password verification test failed after registration")
            
            flash('Registration successful')
            return redirect(url_for('auth.login'))
        except Exception as e:
            logger.error(f"Error during registration: {e}")
            flash('Registration failed')
            return redirect(url_for('auth.register'))
            
    return render_template('register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    username = current_user.username
    logout_user()
    logger.info(f"User logged out: {username}")
    return redirect(url_for('auth.login')) 