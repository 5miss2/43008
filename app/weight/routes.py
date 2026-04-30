from flask import render_template, redirect, url_for, flash, request, make_response, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
import io
import pandas as pd
from app.weight import weight
from app import db
from app.models import WeightRecord, Livestock, Alert
from app.forms import WeightForm

@weight.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    livestock_id = request.args.get('livestock_id', 0, type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    query = WeightRecord.query
    
    if livestock_id:
        query = query.filter_by(livestock_id=livestock_id)
    if start_date:
        query = query.filter(WeightRecord.record_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(WeightRecord.record_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    pagination = query.order_by(WeightRecord.record_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items
    
    livestock_list = Livestock.query.filter_by(status='active').all()
    
    return render_template('weight/index.html',
                          records=records,
                          pagination=pagination,
                          livestock_list=livestock_list,
                          current_livestock=livestock_id,
                          start_date=start_date,
                          end_date=end_date)

@weight.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    livestock_id = request.args.get('livestock_id', 0, type=int)
    form = WeightForm()
    
    if livestock_id:
        form.livestock_id.data = livestock_id
    form.record_date.data = date.today()
    
    if form.validate_on_submit():
        record = WeightRecord(
            livestock_id=form.livestock_id.data,
            weight=form.weight.data,
            unit=form.unit.data,
            record_date=form.record_date.data,
            notes=form.notes.data,
            operator_id=current_user.id
        )
        db.session.add(record)
        
        livestock = Livestock.query.get(form.livestock_id.data)
        if livestock:
            old_weight = livestock.current_weight
            livestock.current_weight = form.weight.data
            
            if old_weight and old_weight < 100 and form.weight.data >= 100:
                alert = Alert(
                    alert_type='weight',
                    title=f'{livestock.tag_number} 达到出栏体重',
                    description=f'当前体重：{form.weight.data} kg，达到出栏标准',
                    alert_date=date.today(),
                    livestock_id=form.livestock_id.data,
                    priority='high'
                )
                db.session.add(alert)
        
        db.session.commit()
        flash('体重记录添加成功！', 'success')
        return redirect(url_for('weight.index'))
    
    return render_template('weight/form.html', form=form, title='添加体重记录')

@weight.route('/<int:id>')
@login_required
def detail(id):
    record = WeightRecord.query.get_or_404(id)
    return render_template('weight/detail.html', record=record)

@weight.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    record = WeightRecord.query.get_or_404(id)
    form = WeightForm(obj=record)
    
    if form.validate_on_submit():
        form.populate_obj(record)
        
        livestock = Livestock.query.get(form.livestock_id.data)
        if livestock:
            livestock.current_weight = form.weight.data
        
        db.session.commit()
        flash('体重记录更新成功！', 'success')
        return redirect(url_for('weight.detail', id=id))
    
    return render_template('weight/form.html', form=form, title='编辑体重记录', record=record)

@weight.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    record = WeightRecord.query.get_or_404(id)
    db.session.delete(record)
    db.session.commit()
    flash('体重记录已删除', 'info')
    return redirect(url_for('weight.index'))

@weight.route('/chart/<int:livestock_id>')
@login_required
def chart(livestock_id):
    livestock = Livestock.query.get_or_404(livestock_id)
    records = WeightRecord.query.filter_by(livestock_id=livestock_id).order_by(WeightRecord.record_date.asc()).all()
    
    dates = [r.record_date.strftime('%Y-%m-%d') for r in records]
    weights = [r.weight for r in records]
    
    return jsonify({
        'dates': dates,
        'weights': weights,
        'livestock': {
            'tag_number': livestock.tag_number,
            'name': livestock.name,
            'species': livestock.species
        }
    })

@weight.route('/export')
@login_required
def export():
    livestock_id = request.args.get('livestock_id', 0, type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    export_format = request.args.get('format', 'excel')
    
    query = WeightRecord.query
    if livestock_id:
        query = query.filter_by(livestock_id=livestock_id)
    if start_date:
        query = query.filter(WeightRecord.record_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(WeightRecord.record_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    records = query.all()
    
    data = []
    for record in records:
        data.append({
            '牲畜耳标': record.livestock.tag_number if record.livestock else '',
            '体重': f"{record.weight} {record.unit}",
            '记录日期': record.record_date.strftime('%Y-%m-%d'),
            '操作人': record.operator.real_name if record.operator else '',
            '备注': record.notes or ''
        })
    
    df = pd.DataFrame(data)
    
    if export_format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='体重记录')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=weight_{datetime.now().strftime('%Y%m%d')}.xlsx"
        response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return response
    else:
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8-sig')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=weight_{datetime.now().strftime('%Y%m%d')}.csv"
        response.headers["Content-type"] = "text/csv; charset=utf-8-sig"
        return response
