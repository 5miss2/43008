from flask import render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from app.main import main
from app import db
from app.models import Livestock, Breeding, Vaccination, Feeding, WeightRecord, Alert, Cost

@main.route('/')
@main.route('/index')
@login_required
def index():
    today = datetime.utcnow().date()
    
    livestock_count = Livestock.query.filter_by(status='active').count()
    male_count = Livestock.query.filter_by(status='active', gender='公').count()
    female_count = Livestock.query.filter_by(status='active', gender='母').count()
    
    breeding_count = Breeding.query.count()
    vaccination_count = Vaccination.query.count()
    feeding_count = Feeding.query.count()
    
    alerts = Alert.query.filter_by(is_read=False).order_by(Alert.alert_date.asc()).limit(10).all()
    
    recent_breeding = Breeding.query.order_by(Breeding.record_date.desc()).limit(5).all()
    recent_vaccination = Vaccination.query.order_by(Vaccination.vaccination_date.desc()).limit(5).all()
    
    today_feeding = Feeding.query.filter_by(feed_date=today).count()
    today_weight = WeightRecord.query.filter_by(record_date=today).count()
    
    total_cost = db.session.query(db.func.sum(Cost.total_amount)).scalar() or 0
    
    upcoming_vaccinations = Vaccination.query.filter(
        Vaccination.next_vaccination_date >= today,
        Vaccination.next_vaccination_date <= today + timedelta(days=7)
    ).all()
    
    context = {
        'livestock_count': livestock_count,
        'male_count': male_count,
        'female_count': female_count,
        'breeding_count': breeding_count,
        'vaccination_count': vaccination_count,
        'feeding_count': feeding_count,
        'alerts': alerts,
        'recent_breeding': recent_breeding,
        'recent_vaccination': recent_vaccination,
        'today_feeding': today_feeding,
        'today_weight': today_weight,
        'total_cost': round(total_cost, 2),
        'upcoming_vaccinations': upcoming_vaccinations,
    }
    
    return render_template('index.html', **context)

@main.route('/dashboard')
@login_required
def dashboard():
    return redirect(url_for('main.index'))
