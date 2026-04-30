from flask import render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required, current_user
from datetime import datetime
import io
import pandas as pd
from app.vaccination import vaccination
from app import db
from app.models import Vaccination, Livestock, Alert
from app.forms import VaccinationForm

@vaccination.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    vaccine_name = request.args.get('vaccine', '')
    livestock_id = request.args.get('livestock_id', 0, type=int)
    
    query = Vaccination.query
    
    if vaccine_name:
        query = query.filter_by(vaccine_name=vaccine_name)
    if livestock_id:
        query = query.filter_by(livestock_id=livestock_id)
    
    pagination = query.order_by(Vaccination.vaccination_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items
    
    livestock_list = Livestock.query.filter_by(status='active').all()
    vaccine_list = db.session.query(Vaccination.vaccine_name).distinct().all()
    vaccine_list = [v[0] for v in vaccine_list]
    
    today = datetime.utcnow().date()
    upcoming = Vaccination.query.filter(
        Vaccination.next_vaccination_date >= today,
        Vaccination.next_vaccination_date <= today
    ).all()
    
    return render_template('vaccination/index.html',
                          records=records,
                          pagination=pagination,
                          livestock_list=livestock_list,
                          vaccine_list=vaccine_list,
                          current_vaccine=vaccine_name,
                          current_livestock=livestock_id,
                          upcoming=upcoming)

@vaccination.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    livestock_id = request.args.get('livestock_id', 0, type=int)
    form = VaccinationForm()
    
    if livestock_id:
        form.livestock_id.data = livestock_id
    
    if form.validate_on_submit():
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
        
        if form.next_vaccination_date.data:
            livestock = Livestock.query.get(form.livestock_id.data)
            alert = Alert(
                alert_type='vaccination',
                title=f'{livestock.tag_number} 疫苗接种提醒',
                description=f'接种疫苗：{form.vaccine_name.data}',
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
def edit(id):
    record = Vaccination.query.get_or_404(id)
    form = VaccinationForm(obj=record)
    
    if form.validate_on_submit():
        old_next_date = record.next_vaccination_date
        form.populate_obj(record)
        
        if form.next_vaccination_date.data and old_next_date != form.next_vaccination_date.data:
            livestock = Livestock.query.get(form.livestock_id.data)
            existing_alert = Alert.query.filter_by(
                livestock_id=form.livestock_id.data,
                alert_type='vaccination',
                title=f'{livestock.tag_number} 疫苗接种提醒'
            ).first()
            
            if existing_alert:
                existing_alert.alert_date = form.next_vaccination_date.data
                existing_alert.is_read = False
            else:
                alert = Alert(
                    alert_type='vaccination',
                    title=f'{livestock.tag_number} 疫苗接种提醒',
                    description=f'接种疫苗：{form.vaccine_name.data}',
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
def delete(id):
    record = Vaccination.query.get_or_404(id)
    db.session.delete(record)
    db.session.commit()
    flash('疫苗接种记录已删除', 'info')
    return redirect(url_for('vaccination.index'))

@vaccination.route('/export')
@login_required
def export():
    vaccine_name = request.args.get('vaccine', '')
    export_format = request.args.get('format', 'excel')
    
    query = Vaccination.query
    if vaccine_name:
        query = query.filter_by(vaccine_name=vaccine_name)
    
    records = query.all()
    
    data = []
    for record in records:
        data.append({
            '牲畜耳标': record.livestock.tag_number if record.livestock else '',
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
