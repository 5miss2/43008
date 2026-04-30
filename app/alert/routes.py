from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta
from app.alert import alert
from app import db
from app.models import Alert, Livestock, Vaccination, Breeding
from app.forms import AlertForm

@alert.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    alert_type = request.args.get('type', '')
    is_read = request.args.get('is_read', '')
    priority = request.args.get('priority', '')
    
    query = Alert.query
    
    if alert_type:
        query = query.filter_by(alert_type=alert_type)
    if is_read != '':
        query = query.filter_by(is_read=is_read == 'true')
    if priority:
        query = query.filter_by(priority=priority)
    
    pagination = query.order_by(Alert.alert_date.desc(), Alert.priority.desc()).paginate(page=page, per_page=per_page, error_out=False)
    alerts = pagination.items
    
    type_list = db.session.query(Alert.alert_type).distinct().all()
    type_list = [t[0] for t in type_list]
    
    today = date.today()
    urgent_count = Alert.query.filter_by(is_read=False, priority='urgent').count()
    today_count = Alert.query.filter_by(alert_date=today, is_read=False).count()
    upcoming = Alert.query.filter(
        Alert.alert_date >= today,
        Alert.alert_date <= today + timedelta(days=7),
        Alert.is_read == False
    ).all()
    
    return render_template('alert/index.html',
                          alerts=alerts,
                          pagination=pagination,
                          type_list=type_list,
                          current_type=alert_type,
                          current_is_read=is_read,
                          current_priority=priority,
                          urgent_count=urgent_count,
                          today_count=today_count,
                          upcoming=upcoming)

@alert.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = AlertForm()
    form.alert_date.data = date.today()
    
    if form.validate_on_submit():
        livestock_id = form.livestock_id.data if form.livestock_id.data != 0 else None
        
        alert_item = Alert(
            alert_type=form.alert_type.data,
            title=form.title.data,
            description=form.description.data,
            alert_date=form.alert_date.data,
            livestock_id=livestock_id,
            priority=form.priority.data,
            notes=form.notes.data
        )
        db.session.add(alert_item)
        db.session.commit()
        flash('预警添加成功！', 'success')
        return redirect(url_for('alert.index'))
    
    return render_template('alert/form.html', form=form, title='添加预警')

@alert.route('/<int:id>')
@login_required
def detail(id):
    alert_item = Alert.query.get_or_404(id)
    return render_template('alert/detail.html', alert=alert_item)

@alert.route('/<int:id>/read', methods=['POST'])
@login_required
def mark_read(id):
    alert_item = Alert.query.get_or_404(id)
    alert_item.is_read = True
    db.session.commit()
    flash('预警已标记为已读', 'info')
    return redirect(url_for('alert.index'))

@alert.route('/<int:id>/unread', methods=['POST'])
@login_required
def mark_unread(id):
    alert_item = Alert.query.get_or_404(id)
    alert_item.is_read = False
    db.session.commit()
    flash('预警已标记为未读', 'info')
    return redirect(url_for('alert.index'))

@alert.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    alert_item = Alert.query.get_or_404(id)
    form = AlertForm(obj=alert_item)
    
    if form.validate_on_submit():
        livestock_id = form.livestock_id.data if form.livestock_id.data != 0 else None
        
        alert_item.alert_type = form.alert_type.data
        alert_item.title = form.title.data
        alert_item.description = form.description.data
        alert_item.alert_date = form.alert_date.data
        alert_item.livestock_id = livestock_id
        alert_item.priority = form.priority.data
        alert_item.notes = form.notes.data
        
        db.session.commit()
        flash('预警更新成功！', 'success')
        return redirect(url_for('alert.detail', id=id))
    
    if alert_item.livestock_id:
        form.livestock_id.data = alert_item.livestock_id
    
    return render_template('alert/form.html', form=form, title='编辑预警', alert=alert_item)

@alert.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    alert_item = Alert.query.get_or_404(id)
    db.session.delete(alert_item)
    db.session.commit()
    flash('预警已删除', 'info')
    return redirect(url_for('alert.index'))

@alert.route('/generate', methods=['POST'])
@login_required
def generate_alerts():
    today = date.today()
    generated_count = 0
    
    for v in Vaccination.query.filter(
        Vaccination.next_vaccination_date != None,
        Vaccination.next_vaccination_date <= today + timedelta(days=7),
        Vaccination.next_vaccination_date >= today
    ).all():
        existing = Alert.query.filter_by(
            livestock_id=v.livestock_id,
            alert_type='vaccination',
            alert_date=v.next_vaccination_date
        ).first()
        
        if not existing and v.livestock:
            alert_item = Alert(
                alert_type='vaccination',
                title=f'{v.livestock.tag_number} 疫苗接种提醒',
                description=f'接种疫苗：{v.vaccine_name}',
                alert_date=v.next_vaccination_date,
                livestock_id=v.livestock_id,
                priority='normal'
            )
            db.session.add(alert_item)
            generated_count += 1
    
    for b in Breeding.query.filter(
        Breeding.expected_delivery_date != None,
        Breeding.expected_delivery_date <= today + timedelta(days=7),
        Breeding.expected_delivery_date >= today
    ).all():
        existing = Alert.query.filter_by(
            livestock_id=b.livestock_id,
            alert_type='delivery',
            alert_date=b.expected_delivery_date
        ).first()
        
        if not existing and b.livestock:
            alert_item = Alert(
                alert_type='delivery',
                title=f'{b.livestock.tag_number} 预产期提醒',
                description=f'预计分娩日期：{b.expected_delivery_date}',
                alert_date=b.expected_delivery_date,
                livestock_id=b.livestock_id,
                priority='high'
            )
            db.session.add(alert_item)
            generated_count += 1
    
    db.session.commit()
    flash(f'成功生成 {generated_count} 条预警', 'success')
    return redirect(url_for('alert.index'))
