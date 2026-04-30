from flask import render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required, current_user
from datetime import datetime
import io
import pandas as pd
from app.breeding import breeding
from app import db
from app.models import Breeding, Livestock
from app.forms import BreedingForm

@breeding.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    breeding_type = request.args.get('type', '')
    livestock_id = request.args.get('livestock_id', 0, type=int)
    
    query = Breeding.query
    
    if breeding_type:
        query = query.filter_by(breeding_type=breeding_type)
    if livestock_id:
        query = query.filter_by(livestock_id=livestock_id)
    
    pagination = query.order_by(Breeding.record_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items
    
    livestock_list = Livestock.query.filter_by(status='active').all()
    type_list = db.session.query(Breeding.breeding_type).distinct().all()
    type_list = [t[0] for t in type_list]
    
    return render_template('breeding/index.html',
                          records=records,
                          pagination=pagination,
                          livestock_list=livestock_list,
                          type_list=type_list,
                          current_type=breeding_type,
                          current_livestock=livestock_id)

@breeding.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    livestock_id = request.args.get('livestock_id', 0, type=int)
    form = BreedingForm()
    
    if livestock_id:
        form.livestock_id.data = livestock_id
    
    if form.validate_on_submit():
        record = Breeding(
            livestock_id=form.livestock_id.data,
            breeding_type=form.breeding_type.data,
            record_date=form.record_date.data,
            partner_tag=form.partner_tag.data,
            method=form.method.data,
            expected_delivery_date=form.expected_delivery_date.data,
            actual_delivery_date=form.actual_delivery_date.data,
            offspring_count=form.offspring_count.data,
            offspring_healthy=form.offspring_healthy.data,
            notes=form.notes.data,
            operator_id=current_user.id
        )
        db.session.add(record)
        db.session.commit()
        flash('繁育记录添加成功！', 'success')
        return redirect(url_for('breeding.index'))
    
    return render_template('breeding/form.html', form=form, title='添加繁育记录')

@breeding.route('/<int:id>')
@login_required
def detail(id):
    record = Breeding.query.get_or_404(id)
    return render_template('breeding/detail.html', record=record)

@breeding.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    record = Breeding.query.get_or_404(id)
    form = BreedingForm(obj=record)
    
    if form.validate_on_submit():
        form.populate_obj(record)
        db.session.commit()
        flash('繁育记录更新成功！', 'success')
        return redirect(url_for('breeding.detail', id=id))
    
    return render_template('breeding/form.html', form=form, title='编辑繁育记录', record=record)

@breeding.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    record = Breeding.query.get_or_404(id)
    db.session.delete(record)
    db.session.commit()
    flash('繁育记录已删除', 'info')
    return redirect(url_for('breeding.index'))

@breeding.route('/export')
@login_required
def export():
    breeding_type = request.args.get('type', '')
    export_format = request.args.get('format', 'excel')
    
    query = Breeding.query
    if breeding_type:
        query = query.filter_by(breeding_type=breeding_type)
    
    records = query.all()
    
    data = []
    for record in records:
        data.append({
            '牲畜耳标': record.livestock.tag_number if record.livestock else '',
            '繁育类型': record.breeding_type,
            '记录日期': record.record_date.strftime('%Y-%m-%d'),
            '配种对象': record.partner_tag or '',
            '配种方式': record.method or '',
            '预产期': record.expected_delivery_date.strftime('%Y-%m-%d') if record.expected_delivery_date else '',
            '实际分娩日期': record.actual_delivery_date.strftime('%Y-%m-%d') if record.actual_delivery_date else '',
            '产仔数量': record.offspring_count or '',
            '健康仔数': record.offspring_healthy or '',
            '操作人': record.operator.real_name if record.operator else '',
            '备注': record.notes or ''
        })
    
    df = pd.DataFrame(data)
    
    if export_format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='繁育记录')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=breeding_{datetime.now().strftime('%Y%m%d')}.xlsx"
        response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return response
    else:
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8-sig')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=breeding_{datetime.now().strftime('%Y%m%d')}.csv"
        response.headers["Content-type"] = "text/csv; charset=utf-8-sig"
        return response
