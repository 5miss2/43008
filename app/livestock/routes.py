from flask import render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required, current_user
from datetime import datetime
import io
import pandas as pd
from app.livestock import livestock
from app import db
from app.models import Livestock, WeightRecord
from app.forms import LivestockForm

@livestock.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    species = request.args.get('species', '')
    status = request.args.get('status', 'active')
    search = request.args.get('search', '')
    
    query = Livestock.query
    
    if species:
        query = query.filter_by(species=species)
    if status:
        query = query.filter_by(status=status)
    if search:
        query = query.filter(
            db.or_(
                Livestock.tag_number.contains(search),
                Livestock.name.contains(search),
                Livestock.breed.contains(search)
            )
        )
    
    pagination = query.order_by(Livestock.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    livestock_list = pagination.items
    
    species_list = db.session.query(Livestock.species).distinct().all()
    species_list = [s[0] for s in species_list]
    
    return render_template('livestock/index.html', 
                          livestock_list=livestock_list, 
                          pagination=pagination,
                          species_list=species_list,
                          current_species=species,
                          current_status=status,
                          search=search)

@livestock.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = LivestockForm()
    if form.validate_on_submit():
        existing = Livestock.query.filter_by(tag_number=form.tag_number.data).first()
        if existing:
            flash('耳标编号已存在，请使用其他编号', 'danger')
            return render_template('livestock/form.html', form=form, title='添加牲畜')
        
        livestock_item = Livestock(
            tag_number=form.tag_number.data,
            name=form.name.data,
            species=form.species.data,
            breed=form.breed.data,
            gender=form.gender.data,
            birth_date=form.birth_date.data,
            birth_weight=form.birth_weight.data,
            current_weight=form.current_weight.data,
            status=form.status.data,
            barn=form.barn.data,
            pen=form.pen.data,
            notes=form.notes.data,
            creator_id=current_user.id
        )
        db.session.add(livestock_item)
        
        if form.current_weight.data:
            weight_record = WeightRecord(
                livestock=livestock_item,
                weight=form.current_weight.data,
                record_date=datetime.utcnow().date(),
                operator_id=current_user.id
            )
            db.session.add(weight_record)
        
        db.session.commit()
        flash('牲畜档案添加成功！', 'success')
        return redirect(url_for('livestock.index'))
    
    return render_template('livestock/form.html', form=form, title='添加牲畜')

@livestock.route('/<int:id>')
@login_required
def detail(id):
    livestock_item = Livestock.query.get_or_404(id)
    weight_records = WeightRecord.query.filter_by(livestock_id=id).order_by(WeightRecord.record_date.desc()).all()
    
    return render_template('livestock/detail.html', 
                          livestock=livestock_item,
                          weight_records=weight_records)

@livestock.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    livestock_item = Livestock.query.get_or_404(id)
    form = LivestockForm(obj=livestock_item)
    
    if form.validate_on_submit():
        if form.tag_number.data != livestock_item.tag_number:
            existing = Livestock.query.filter_by(tag_number=form.tag_number.data).first()
            if existing:
                flash('耳标编号已存在，请使用其他编号', 'danger')
                return render_template('livestock/form.html', form=form, title='编辑牲畜', livestock=livestock_item)
        
        old_weight = livestock_item.current_weight
        
        form.populate_obj(livestock_item)
        
        if form.current_weight.data and (old_weight is None or old_weight != form.current_weight.data):
            latest_record = WeightRecord.query.filter_by(livestock_id=id).order_by(WeightRecord.record_date.desc()).first()
            if not latest_record or latest_record.weight != form.current_weight.data:
                weight_record = WeightRecord(
                    livestock=livestock_item,
                    weight=form.current_weight.data,
                    record_date=datetime.utcnow().date(),
                    operator_id=current_user.id
                )
                db.session.add(weight_record)
        
        db.session.commit()
        flash('牲畜档案更新成功！', 'success')
        return redirect(url_for('livestock.detail', id=id))
    
    return render_template('livestock/form.html', form=form, title='编辑牲畜', livestock=livestock_item)

@livestock.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    livestock_item = Livestock.query.get_or_404(id)
    tag_number = livestock_item.tag_number
    db.session.delete(livestock_item)
    db.session.commit()
    flash(f'牲畜 {tag_number} 已删除', 'info')
    return redirect(url_for('livestock.index'))

@livestock.route('/export')
@login_required
def export():
    species = request.args.get('species', '')
    status = request.args.get('status', 'active')
    export_format = request.args.get('format', 'excel')
    
    query = Livestock.query
    if species:
        query = query.filter_by(species=species)
    if status:
        query = query.filter_by(status=status)
    
    livestock_list = query.all()
    
    data = []
    for item in livestock_list:
        data.append({
            '耳标编号': item.tag_number,
            '名称': item.name or '',
            '种类': item.species,
            '品种': item.breed or '',
            '性别': item.gender,
            '出生日期': item.birth_date.strftime('%Y-%m-%d') if item.birth_date else '',
            '出生体重(kg)': item.birth_weight or '',
            '当前体重(kg)': item.current_weight or '',
            '状态': {'active': '正常', 'sick': '患病', 'sold': '已出售', 'dead': '已死亡'}.get(item.status, item.status),
            '栏舍': item.barn or '',
            '圈号': item.pen or '',
            '备注': item.notes or ''
        })
    
    df = pd.DataFrame(data)
    
    if export_format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='牲畜档案')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=livestock_{datetime.now().strftime('%Y%m%d')}.xlsx"
        response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return response
    else:
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8-sig')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=livestock_{datetime.now().strftime('%Y%m%d')}.csv"
        response.headers["Content-type"] = "text/csv; charset=utf-8-sig"
        return response
