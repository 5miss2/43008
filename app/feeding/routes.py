from flask import render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required, current_user
from datetime import datetime, date
import io
import pandas as pd
from app.feeding import feeding
from app import db
from app.models import Feeding, Livestock
from app.forms import FeedingForm

@feeding.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    feed_type = request.args.get('feed_type', '')
    livestock_id = request.args.get('livestock_id', 0, type=int)
    feed_date = request.args.get('feed_date', '')
    
    query = Feeding.query
    
    if feed_type:
        query = query.filter_by(feed_type=feed_type)
    if livestock_id:
        query = query.filter_by(livestock_id=livestock_id)
    if feed_date:
        query = query.filter_by(feed_date=datetime.strptime(feed_date, '%Y-%m-%d').date())
    
    pagination = query.order_by(Feeding.feed_date.desc(), Feeding.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items
    
    livestock_list = Livestock.query.filter_by(status='active').all()
    feed_type_list = db.session.query(Feeding.feed_type).distinct().all()
    feed_type_list = [f[0] for f in feed_type_list]
    
    today = date.today()
    today_feeding = Feeding.query.filter_by(feed_date=today).all()
    today_total = sum(r.quantity for r in today_feeding) if today_feeding else 0
    
    return render_template('feeding/index.html',
                          records=records,
                          pagination=pagination,
                          livestock_list=livestock_list,
                          feed_type_list=feed_type_list,
                          current_feed_type=feed_type,
                          current_livestock=livestock_id,
                          current_date=feed_date,
                          today_total=today_total,
                          today=today.strftime('%Y-%m-%d'))

@feeding.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    livestock_id = request.args.get('livestock_id', 0, type=int)
    form = FeedingForm()
    
    if livestock_id:
        form.livestock_id.data = livestock_id
    form.feed_date.data = date.today()
    
    if form.validate_on_submit():
        record = Feeding(
            livestock_id=form.livestock_id.data,
            feed_type=form.feed_type.data,
            feed_batch=form.feed_batch.data,
            feed_date=form.feed_date.data,
            quantity=form.quantity.data,
            unit=form.unit.data,
            feeding_time=form.feeding_time.data,
            notes=form.notes.data,
            operator_id=current_user.id
        )
        db.session.add(record)
        db.session.commit()
        flash('饲料投喂记录添加成功！', 'success')
        return redirect(url_for('feeding.index'))
    
    return render_template('feeding/form.html', form=form, title='添加饲料投喂记录')

@feeding.route('/<int:id>')
@login_required
def detail(id):
    record = Feeding.query.get_or_404(id)
    return render_template('feeding/detail.html', record=record)

@feeding.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    record = Feeding.query.get_or_404(id)
    form = FeedingForm(obj=record)
    
    if form.validate_on_submit():
        form.populate_obj(record)
        db.session.commit()
        flash('饲料投喂记录更新成功！', 'success')
        return redirect(url_for('feeding.detail', id=id))
    
    return render_template('feeding/form.html', form=form, title='编辑饲料投喂记录', record=record)

@feeding.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    record = Feeding.query.get_or_404(id)
    db.session.delete(record)
    db.session.commit()
    flash('饲料投喂记录已删除', 'info')
    return redirect(url_for('feeding.index'))

@feeding.route('/export')
@login_required
def export():
    feed_type = request.args.get('feed_type', '')
    feed_date = request.args.get('feed_date', '')
    export_format = request.args.get('format', 'excel')
    
    query = Feeding.query
    if feed_type:
        query = query.filter_by(feed_type=feed_type)
    if feed_date:
        query = query.filter_by(feed_date=datetime.strptime(feed_date, '%Y-%m-%d').date())
    
    records = query.all()
    
    data = []
    for record in records:
        data.append({
            '牲畜耳标': record.livestock.tag_number if record.livestock else '',
            '饲料类型': record.feed_type,
            '饲料批号': record.feed_batch or '',
            '投喂日期': record.feed_date.strftime('%Y-%m-%d'),
            '投喂时间': record.feeding_time or '',
            '投喂数量': f"{record.quantity} {record.unit}",
            '操作人': record.operator.real_name if record.operator else '',
            '备注': record.notes or ''
        })
    
    df = pd.DataFrame(data)
    
    if export_format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='饲料投喂记录')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=feeding_{datetime.now().strftime('%Y%m%d')}.xlsx"
        response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return response
    else:
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8-sig')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=feeding_{datetime.now().strftime('%Y%m%d')}.csv"
        response.headers["Content-type"] = "text/csv; charset=utf-8-sig"
        return response
