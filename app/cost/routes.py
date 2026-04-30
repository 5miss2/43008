from flask import render_template, redirect, url_for, flash, request, make_response, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
import io
import pandas as pd
from app.cost import cost
from app import db
from app.models import Cost
from app.forms import CostForm

@cost.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    cost_type = request.args.get('type', '')
    category = request.args.get('category', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    query = Cost.query
    
    if cost_type:
        query = query.filter_by(cost_type=cost_type)
    if category:
        query = query.filter_by(category=category)
    if start_date:
        query = query.filter(Cost.cost_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Cost.cost_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    pagination = query.order_by(Cost.cost_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items
    
    type_list = db.session.query(Cost.cost_type).distinct().all()
    type_list = [t[0] for t in type_list]
    
    category_list = db.session.query(Cost.category).distinct().all()
    category_list = [c[0] for c in category_list if c[0]]
    
    total_amount = db.session.query(db.func.sum(Cost.total_amount)).scalar() or 0
    
    type_totals = db.session.query(
        Cost.cost_type,
        db.func.sum(Cost.total_amount).label('total')
    ).group_by(Cost.cost_type).all()
    
    type_stats = {}
    for t, total in type_totals:
        type_stats[t] = round(total, 2)
    
    return render_template('cost/index.html',
                          records=records,
                          pagination=pagination,
                          type_list=type_list,
                          category_list=category_list,
                          current_type=cost_type,
                          current_category=category,
                          start_date=start_date,
                          end_date=end_date,
                          total_amount=round(total_amount, 2),
                          type_stats=type_stats)

@cost.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = CostForm()
    form.cost_date.data = date.today()
    
    if form.validate_on_submit():
        if form.total_amount.data is None or form.total_amount.data == 0:
            total = (form.quantity.data or 0) * (form.unit_price.data or 0)
        else:
            total = form.total_amount.data
        
        record = Cost(
            cost_type=form.cost_type.data,
            category=form.category.data,
            item_name=form.item_name.data,
            quantity=form.quantity.data,
            unit=form.unit.data,
            unit_price=form.unit_price.data,
            total_amount=total,
            cost_date=form.cost_date.data,
            supplier=form.supplier.data,
            invoice_number=form.invoice_number.data,
            notes=form.notes.data,
            creator_id=current_user.id
        )
        db.session.add(record)
        db.session.commit()
        flash('成本记录添加成功！', 'success')
        return redirect(url_for('cost.index'))
    
    return render_template('cost/form.html', form=form, title='添加成本记录')

@cost.route('/<int:id>')
@login_required
def detail(id):
    record = Cost.query.get_or_404(id)
    return render_template('cost/detail.html', record=record)

@cost.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    record = Cost.query.get_or_404(id)
    form = CostForm(obj=record)
    
    if form.validate_on_submit():
        if form.total_amount.data is None or form.total_amount.data == 0:
            total = (form.quantity.data or 0) * (form.unit_price.data or 0)
        else:
            total = form.total_amount.data
        
        form.populate_obj(record)
        record.total_amount = total
        db.session.commit()
        flash('成本记录更新成功！', 'success')
        return redirect(url_for('cost.detail', id=id))
    
    return render_template('cost/form.html', form=form, title='编辑成本记录', record=record)

@cost.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    record = Cost.query.get_or_404(id)
    db.session.delete(record)
    db.session.commit()
    flash('成本记录已删除', 'info')
    return redirect(url_for('cost.index'))

@cost.route('/stats')
@login_required
def stats():
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    query = Cost.query
    if start_date:
        query = query.filter(Cost.cost_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Cost.cost_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    total_amount = db.session.query(db.func.sum(Cost.total_amount)).scalar() or 0
    
    type_totals = db.session.query(
        Cost.cost_type,
        db.func.sum(Cost.total_amount).label('total')
    ).group_by(Cost.cost_type).all()
    
    type_names = {
        'feed': '饲料',
        'vaccine': '疫苗',
        'medicine': '药品',
        'labor': '人工',
        'equipment': '设备',
        'other': '其他'
    }
    
    type_stats = []
    for cost_type, total in type_totals:
        type_stats.append({
            'name': type_names.get(cost_type, cost_type),
            'value': round(total, 2)
        })
    
    monthly_stats = db.session.query(
        db.func.strftime('%Y-%m', Cost.cost_date).label('month'),
        db.func.sum(Cost.total_amount).label('total')
    ).group_by(db.func.strftime('%Y-%m', Cost.cost_date)).order_by('month').all()
    
    monthly_labels = [m for m, _ in monthly_stats]
    monthly_values = [round(v, 2) for _, v in monthly_stats]
    
    return jsonify({
        'total_amount': round(total_amount, 2),
        'type_stats': type_stats,
        'monthly_labels': monthly_labels,
        'monthly_values': monthly_values
    })

@cost.route('/export')
@login_required
def export():
    cost_type = request.args.get('type', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    export_format = request.args.get('format', 'excel')
    
    query = Cost.query
    if cost_type:
        query = query.filter_by(cost_type=cost_type)
    if start_date:
        query = query.filter(Cost.cost_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Cost.cost_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    records = query.all()
    
    type_names = {
        'feed': '饲料',
        'vaccine': '疫苗',
        'medicine': '药品',
        'labor': '人工',
        'equipment': '设备',
        'other': '其他'
    }
    
    data = []
    for record in records:
        data.append({
            '成本类型': type_names.get(record.cost_type, record.cost_type),
            '分类': record.category or '',
            '项目名称': record.item_name,
            '数量': f"{record.quantity or ''} {record.unit or ''}",
            '单价': record.unit_price or '',
            '总金额': record.total_amount,
            '发生日期': record.cost_date.strftime('%Y-%m-%d'),
            '供应商': record.supplier or '',
            '发票号码': record.invoice_number or '',
            '录入人': record.creator.real_name if record.creator else '',
            '备注': record.notes or ''
        })
    
    df = pd.DataFrame(data)
    
    if export_format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='成本记录')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=cost_{datetime.now().strftime('%Y%m%d')}.xlsx"
        response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return response
    else:
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8-sig')
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=cost_{datetime.now().strftime('%Y%m%d')}.csv"
        response.headers["Content-type"] = "text/csv; charset=utf-8-sig"
        return response
