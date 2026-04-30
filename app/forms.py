from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, DateField, FloatField, SelectField, TextAreaField, IntegerField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, Optional, NumberRange
from app.models import User, Livestock

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')

class RegistrationForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    password = PasswordField('密码', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    real_name = StringField('真实姓名', validators=[Optional(), Length(max=64)])
    phone = StringField('联系电话', validators=[Optional(), Length(max=20)])
    role = SelectField('角色', choices=[
        ('user', '普通用户'),
        ('feeder', '饲养员'),
        ('veterinarian', '兽医'),
        ('manager', '管理员'),
        ('admin', '超级管理员')
    ], default='user')
    submit = SubmitField('注册')
    
    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError('用户名已被使用')
    
    def validate_email(self, field):
        if User.query.filter_by(email=field.data).first():
            raise ValidationError('邮箱已被注册')

class LivestockForm(FlaskForm):
    tag_number = StringField('耳标编号', validators=[DataRequired(), Length(max=50)])
    name = StringField('名称', validators=[Optional(), Length(max=100)])
    species = SelectField('种类', choices=[
        ('牛', '牛'), ('羊', '羊'), ('猪', '猪'), ('鸡', '鸡'), 
        ('鸭', '鸭'), ('鹅', '鹅'), ('其他', '其他')
    ], validators=[DataRequired()])
    breed = StringField('品种', validators=[Optional(), Length(max=50)])
    gender = SelectField('性别', choices=[('公', '公'), ('母', '母')], validators=[DataRequired()])
    birth_date = DateField('出生日期', format='%Y-%m-%d', validators=[Optional()])
    birth_weight = FloatField('出生体重(kg)', validators=[Optional(), NumberRange(min=0)])
    current_weight = FloatField('当前体重(kg)', validators=[Optional(), NumberRange(min=0)])
    status = SelectField('状态', choices=[
        ('active', '正常'), ('sick', '患病'), ('sold', '已出售'), ('dead', '已死亡')
    ], default='active')
    barn = StringField('栏舍', validators=[Optional(), Length(max=50)])
    pen = StringField('圈号', validators=[Optional(), Length(max=50)])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')

class BreedingForm(FlaskForm):
    livestock_id = SelectField('牲畜', coerce=int, validators=[DataRequired()])
    breeding_type = SelectField('繁育类型', choices=[
        ('配种', '配种'), ('怀孕', '怀孕确认'), 
        ('分娩', '分娩'), ('断奶', '断奶')
    ], validators=[DataRequired()])
    record_date = DateField('记录日期', format='%Y-%m-%d', validators=[DataRequired()])
    partner_tag = StringField('配种对象耳号', validators=[Optional(), Length(max=50)])
    method = SelectField('配种方式', choices=[
        ('自然交配', '自然交配'), ('人工授精', '人工授精')
    ], validators=[Optional()])
    expected_delivery_date = DateField('预产期', format='%Y-%m-%d', validators=[Optional()])
    actual_delivery_date = DateField('实际分娩日期', format='%Y-%m-%d', validators=[Optional()])
    offspring_count = IntegerField('产仔数量', validators=[Optional(), NumberRange(min=0)])
    offspring_healthy = IntegerField('健康仔数', validators=[Optional(), NumberRange(min=0)])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')
    
    def __init__(self, *args, **kwargs):
        super(BreedingForm, self).__init__(*args, **kwargs)
        self.livestock_id.choices = [(l.id, f'{l.tag_number} - {l.species}') 
                                       for l in Livestock.query.filter_by(status='active').all()]

class VaccinationForm(FlaskForm):
    livestock_id = SelectField('牲畜', coerce=int, validators=[DataRequired()])
    vaccine_name = StringField('疫苗名称', validators=[DataRequired(), Length(max=100)])
    vaccine_batch = StringField('疫苗批号', validators=[Optional(), Length(max=50)])
    manufacturer = StringField('生产厂家', validators=[Optional(), Length(max=100)])
    vaccination_date = DateField('接种日期', format='%Y-%m-%d', validators=[DataRequired()])
    next_vaccination_date = DateField('下次接种日期', format='%Y-%m-%d', validators=[Optional()])
    dosage = FloatField('接种剂量', validators=[Optional(), NumberRange(min=0)])
    dosage_unit = SelectField('剂量单位', choices=[
        ('ml', '毫升(ml)'), ('mg', '毫克(mg)'), ('头份', '头份'), ('羽份', '羽份')
    ], default='ml')
    vaccination_method = SelectField('接种方式', choices=[
        ('肌肉注射', '肌肉注射'), ('皮下注射', '皮下注射'), 
        ('皮内注射', '皮内注射'), ('口服', '口服'), ('滴鼻', '滴鼻'), ('其他', '其他')
    ], validators=[Optional()])
    reaction = TextAreaField('接种反应', validators=[Optional()])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')
    
    def __init__(self, *args, **kwargs):
        super(VaccinationForm, self).__init__(*args, **kwargs)
        self.livestock_id.choices = [(l.id, f'{l.tag_number} - {l.species}') 
                                       for l in Livestock.query.filter_by(status='active').all()]

class FeedingForm(FlaskForm):
    livestock_id = SelectField('牲畜', coerce=int, validators=[DataRequired()])
    feed_type = StringField('饲料类型', validators=[DataRequired(), Length(max=100)])
    feed_batch = StringField('饲料批号', validators=[Optional(), Length(max=50)])
    feed_date = DateField('投喂日期', format='%Y-%m-%d', validators=[DataRequired()])
    quantity = FloatField('投喂数量', validators=[DataRequired(), NumberRange(min=0)])
    unit = SelectField('单位', choices=[
        ('kg', '千克(kg)'), ('g', '克(g)'), ('斤', '斤'), ('袋', '袋'), ('包', '包')
    ], default='kg')
    feeding_time = SelectField('投喂时间', choices=[
        ('早餐', '早餐'), ('午餐', '午餐'), ('晚餐', '晚餐'), ('夜间', '夜间')
    ], validators=[Optional()])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')
    
    def __init__(self, *args, **kwargs):
        super(FeedingForm, self).__init__(*args, **kwargs)
        self.livestock_id.choices = [(l.id, f'{l.tag_number} - {l.species}') 
                                       for l in Livestock.query.filter_by(status='active').all()]

class WeightForm(FlaskForm):
    livestock_id = SelectField('牲畜', coerce=int, validators=[DataRequired()])
    weight = FloatField('体重', validators=[DataRequired(), NumberRange(min=0)])
    unit = SelectField('单位', choices=[('kg', '千克(kg)'), ('g', '克(g)'), ('斤', '斤')], default='kg')
    record_date = DateField('记录日期', format='%Y-%m-%d', validators=[DataRequired()])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')
    
    def __init__(self, *args, **kwargs):
        super(WeightForm, self).__init__(*args, **kwargs)
        self.livestock_id.choices = [(l.id, f'{l.tag_number} - {l.species}') 
                                       for l in Livestock.query.filter_by(status='active').all()]

class AlertForm(FlaskForm):
    alert_type = SelectField('预警类型', choices=[
        ('vaccination', '疫苗接种'), ('delivery', '分娩'), 
        ('weight', '体重监测'), ('custom', '自定义')
    ], validators=[DataRequired()])
    title = StringField('预警标题', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('预警描述', validators=[Optional()])
    alert_date = DateField('预警日期', format='%Y-%m-%d', validators=[DataRequired()])
    livestock_id = SelectField('关联牲畜', coerce=int, validators=[Optional()])
    priority = SelectField('优先级', choices=[
        ('low', '低'), ('normal', '普通'), ('high', '高'), ('urgent', '紧急')
    ], default='normal')
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')
    
    def __init__(self, *args, **kwargs):
        super(AlertForm, self).__init__(*args, **kwargs)
        self.livestock_id.choices = [(0, '无关联')] + [
            (l.id, f'{l.tag_number} - {l.species}') 
            for l in Livestock.query.filter_by(status='active').all()
        ]

class CostForm(FlaskForm):
    cost_type = SelectField('成本类型', choices=[
        ('feed', '饲料'), ('vaccine', '疫苗'), ('medicine', '药品'),
        ('labor', '人工'), ('equipment', '设备'), ('other', '其他')
    ], validators=[DataRequired()])
    category = StringField('分类', validators=[Optional(), Length(max=100)])
    item_name = StringField('项目名称', validators=[DataRequired(), Length(max=200)])
    quantity = FloatField('数量', validators=[DataRequired(), NumberRange(min=0)])
    unit = StringField('单位', validators=[Optional(), Length(max=20)])
    unit_price = FloatField('单价', validators=[DataRequired(), NumberRange(min=0)])
    total_amount = FloatField('总金额', validators=[DataRequired(), NumberRange(min=0)])
    cost_date = DateField('发生日期', format='%Y-%m-%d', validators=[DataRequired()])
    supplier = StringField('供应商', validators=[Optional(), Length(max=200)])
    invoice_number = StringField('发票号码', validators=[Optional(), Length(max=50)])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')
