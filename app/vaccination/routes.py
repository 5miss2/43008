from flask import render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from functools import wraps
import io
import pandas as pd
from app.vaccination import vaccination
from app import db
from app.models import Vaccination, Livestock, Alert
from app.forms import VaccinationForm

def veterinarian_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if not current_user.is_veterinarian() and not current_user.is_manager():
            flash('您没有权限执行此操作，需要兽医或管理员权限', 'danger')
            return redirect(url_for('vaccination.index'))
        return f(*args, **kwargs)
    return decorated_function

@vaccination.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    vaccine_name = request.args.get('vaccine', '')
    livestock_id = request.args.get('livestock_id', 0, type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    query = Vaccination.query
    
    if vaccine_name:
        query = query.filter_by(vaccine_name=vaccine_name)
    if livestock_id:
        query = query.filter_by(livestock_id=livestock_id)
    if start_date:
        try:
            query = query.filter(Vaccination.vaccination_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
        except ValueError:
            pass
    if end_date:
        try:
            query = query.filter(Vaccination.vaccination_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
        except ValueError:
            pass
    
    pagination = query.order_by(Vaccination.vaccination_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items
    
    livestock_list = Livestock.query.filter_by(status='active').all()
    vaccine_list = db.session.query(Vaccination.vaccine_name).distinct().all()
    vaccine_list = [v[0] for v in vaccine_list]
    
    today = datetime.utcnow().date()
    upcoming = Vaccination.query.filter(
        Vaccination.next_vaccination_date >= today,
        Vaccination.next_vaccination_date <= today + timedelta(days=7)
    ).all()
    
    expired = Vaccination.query.filter(
        Vaccination.next_vaccination_date < today,
        Vaccination.next_vaccination_date != None
    ).count()
    
    return render_template('vaccination/index.html',
                          records=records,
                          pagination=pagination,
                          livestock_list=livestock_list,
                          vaccine_list=vaccine_list,
                          current_vaccine=vaccine_name,
                          current_livestock=livestock_id,
                          start_date=start_date,
                          end_date=end_date,
                          upcoming=upcoming,
                          expired_count=expired,
                          today=today)

@vaccination.route('/add', methods=['GET', 'POST'])
@login_required
@veterinarian_required
def add():
    livestock_id = request.args.get('livestock_id', 0, type=int)
    form = VaccinationForm()
    
    if livestock_id:
        form.livestock_id.data = livestock_id
    
    if form.validate_on_submit():
        if form.next_vaccination_date.data and form.next_vaccination_date.data <= form.vaccination_date.data:
            flash('下次接种日期必须晚于接种日期', 'danger')
            return render_template('vaccination/form.html', form=form, title='添加疫苗接种记录')
        
        record = Vaccination(
            livestock_id=form.livestock_id.data,
            vaccine_name=form.vaccine_name.data,
            vaccine_batch=form.vaccine_batch.data,
            manufacturer=form.manufacturer.data,
            vaccination_date=form.vaccination_date.data,
            next_vaccination_date=form.next_vaccination_date.data,
            dosage=form.dosage.data,
            dosage_unit=form.dosage_unit.data,
            vaccination_method=form.vaccination_method.data,
            reaction=form.reaction.data,
            notes=form.notes.data,
            operator_id=current_user.id
        )
        db.session.add(record)
        db.session.flush()
        
        if form.next_vaccination_date.data:
            livestock = Livestock.query.get(form.livestock_id.data)
            if livestock:
                existing_alert = Alert.query.filter_by(
                    livestock_id=form.livestock_id.data,
                    alert_type='vaccination',
                    alert_date=form.next_vaccination_date.data
                ).first()
                
                if not existing_alert:
                    alert = Alert(
                        alert_type='vaccination',
                        title=f'{livestock.tag_number} 疫苗接种提醒',
                        description=f'接种疫苗：{form.vaccine_name.data}，批号：{form.vaccine_batch.data or "无"}',
                        alert_date=form.next_vaccination_date.data,
                        livestock_id=form.livestock_id.data,
                        priority='normal'
                    )
                    db.session.add(alert)
        
        db.session.commit()
        flash('疫苗接种记录添加成功！', 'success')
        return redirect(url_for('vaccination.index'))
    
    return render_template('vaccination/form.html', form=form, title='添加疫苗接种记录')

@vaccination.route('/<int:id>')
@login_required
def detail(id):
    record = Vaccination.query.get_or_404(id)
    return render_template('vaccination/detail.html', record=record)

@vaccination.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@veterinarian_required
def edit(id):
    record = Vaccination.query.get_or_404(id)
    form = VaccinationForm(obj=record)
    
    if form.validate_on_submit():
        if form.next_vaccination_date.data and form.next_vaccination_date.data <= form.vaccination_date.data:
            flash('下次接种日期必须晚于接种日期', 'danger')
            return render_template('vaccination/form.html', form=form, title='编辑疫苗接种记录', record=record)
        
        old_next_date = record.next_vaccination_date
        old_livestock_id = record.livestock_id
        old_vaccine_name = record.vaccine_name
        
        form.populate_obj(record)
        
        livestock = Livestock.query.get(form.livestock_id.data)
        livestock_tag = livestock.tag_number if livestock else '未知'
        
        if old_next_date and not form.next_vaccination_date.data:
            alerts_to_delete = Alert.query.filter_by(
                livestock_id=old_livestock_id,
                alert_type='vaccination',
                alert_date=old_next_date
            ).all()
            for alert in alerts_to_delete:
                db.session.delete(alert)
            flash('已移除相关的接种提醒', 'info')
        
        elif form.next_vaccination_date.data and old_next_date != form.next_vaccination_date.data:
            if livestock:
                if old_next_date:
                    old_alerts = Alert.query.filter_by(
                        livestock_id=old_livestock_id,
                        alert_type='vaccination',
                        alert_date=old_next_date
                    ).all()
                    for alert in old_alerts:
                        db.session.delete(alert)
                
                existing_alert = Alert.query.filter_by(
                    livestock_id=form.livestock_id.data,
                    alert_type='vaccination',
                    alert_date=form.next_vaccination_date.data
                ).first()
                
                if existing_alert:
                    existing_alert.title = f'{livestock_tag} 疫苗接种提醒'
                    existing_alert.description = f'接种疫苗：{form.vaccine_name.data}'
                    existing_alert.is_read = False
                else:
                    alert = Alert(
                        alert_type='vaccination',
                        title=f'{livestock_tag} 疫苗接种提醒',
                        description=f'接种疫苗：{form.vaccine_name.data}，批号：{form.vaccine_batch.data or "无"}',
                        alert_date=form.next_vaccination_date.data,
                        livestock_id=form.livestock_id.data,
                        priority='normal'
                    )
                    db.session.add(alert)
        
        db.session.commit()
        flash('疫苗接种记录更新成功！', 'success')
        return redirect(url_for('vaccination.detail', id=id))
    
    return render_template('vaccination/form.html', form=form, title='编辑疫苗接种记录', record=record)

@vaccination.route('/<int:id>/delete', methods=['POST'])
@login_required
@veterinarian_required
def delete(id):
    record = Vaccination.query.get_or_404(id)
    
    if record.next_vaccination_date:
        alerts_to_delete = Alert.query.filter_by(
            livestock_id=record.livestock_id,
            alert_type='vaccination',
            alert_date=record.next_vaccination_date
        ).all()
        for alert in alerts_to_delete:
            db.session.delete(alert)
    
    vaccine_name = record.vaccine_name
    livestock_tag = record.livestock.tag_number if record.livestock else '未知'
    
    db.session.delete(record)
    db.session.commit()
    
    flash(f'已删除 {livestock_tag} 的 {vaccine_name} 接种记录及相关提醒', 'info')
    return redirect(url_for('vaccination.index'))

@vaccination.route('/export')
@login_required
def export():
    vaccine_name = request.args.get('vaccine', '')
    livestock_id = request.args.get('livestock_id', 0, type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    export_format = request.args.get('format', 'excel')
    
    query = Vaccination.query
    if vaccine_name:
        query = query.filter_by(vaccine_name=vaccine_name)
    if livestock_id:
        query = query.filter_by(livestock_id=livestock_id)
    if start_date:
        try:
            query = query.filter(Vaccination.vaccination_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
        except ValueError:
            pass
    if end_date:
        try:
            query = query.filter(Vaccination.vaccination_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
        except ValueError:
            pass
    
    records = query.all()
    
    data = []
    for record in records:
        data.append({
            '牲畜耳标': record.livestock.tag_number if record.livestock else '',
            '牲畜种类': record.livestock.species if record.livestock else '',
            '疫苗名称': record.vaccine_name,
            '疫苗批号': record.vaccine_batch or '',
            '生产厂家': record.manufacturer or '',
            '接种日期': record.vaccination_date.strftime('%Y-%m-%d'),
            '下次接种日期': record.next_vaccination_date.strftime('%Y-%m-%d') if record.next_vaccination_date else '',
            '接种剂量': f"{record.dosage or ''} {record.dosage_unit or ''}",
            '接种方式': record.vaccination_method or '',
            '接种反应': record.reaction or '',
            '操作人': record.operator.real_name if record.operator else '',
            '备注': record.notes or ''
        })
    
    df = pd.DataFrame(data)
    
    if export_format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='疫苗接种记录')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=vaccination_{datetime.now().strftime('%Y%m%d')}.xlsx"
        response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return response
    else:
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8-sig')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=vaccination_{datetime.now().strftime('%Y%m%d')}.csv"
        response.headers["Content-type"] = "text/csv; charset=utf-8-sig"
        return response
