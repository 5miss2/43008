from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True, nullable=False)
    email = db.Column(db.String(120), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='user')  # admin, manager, veterinarian, feeder, user
    real_name = db.Column(db.String(64))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    livestock_records = db.relationship('Livestock', backref='creator', lazy='dynamic')
    breeding_records = db.relationship('Breeding', backref='operator', lazy='dynamic')
    vaccination_records = db.relationship('Vaccination', backref='operator', lazy='dynamic')
    feeding_records = db.relationship('Feeding', backref='operator', lazy='dynamic')
    weight_records = db.relationship('WeightRecord', backref='operator', lazy='dynamic')
    cost_records = db.relationship('Cost', backref='creator', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_manager(self):
        return self.role in ['admin', 'manager']
    
    def is_veterinarian(self):
        return self.role in ['admin', 'manager', 'veterinarian']
    
    def is_feeder(self):
        return self.role in ['admin', 'manager', 'feeder']
    
    def __repr__(self):
        return f'<User {self.username}>'

class Livestock(db.Model):
    __tablename__ = 'livestock'
    
    id = db.Column(db.Integer, primary_key=True)
    tag_number = db.Column(db.String(50), unique=True, index=True, nullable=False)
    name = db.Column(db.String(100))
    species = db.Column(db.String(50), nullable=False)  # 牛、羊、猪、鸡等
    breed = db.Column(db.String(50))  # 品种
    gender = db.Column(db.String(10))  # 公/母
    birth_date = db.Column(db.Date)
    birth_weight = db.Column(db.Float)
    current_weight = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='active')  # active, sold, sick, dead
    barn = db.Column(db.String(50))  # 栏舍
    pen = db.Column(db.String(50))  # 圈号
    notes = db.Column(db.Text)
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    breeding_records = db.relationship('Breeding', backref='livestock', lazy='dynamic')
    vaccination_records = db.relationship('Vaccination', backref='livestock', lazy='dynamic')
    feeding_records = db.relationship('Feeding', backref='livestock', lazy='dynamic')
    weight_records = db.relationship('WeightRecord', backref='livestock', lazy='dynamic')
    
    def get_age_days(self):
        if self.birth_date:
            today = datetime.utcnow().date()
            return (today - self.birth_date).days
        return None
    
    def get_age_months(self):
        days = self.get_age_days()
        return round(days / 30.44, 1) if days else None
    
    def get_latest_weight(self):
        latest = self.weight_records.order_by(WeightRecord.record_date.desc()).first()
        return latest.weight if latest else self.current_weight
    
    def __repr__(self):
        return f'<Livestock {self.tag_number}>'

class Breeding(db.Model):
    __tablename__ = 'breeding'
    
    id = db.Column(db.Integer, primary_key=True)
    livestock_id = db.Column(db.Integer, db.ForeignKey('livestock.id'), nullable=False)
    breeding_type = db.Column(db.String(20), nullable=False)  # 配种、怀孕、分娩、断奶
    record_date = db.Column(db.Date, nullable=False)
    partner_tag = db.Column(db.String(50))  # 配种对象耳号
    method = db.Column(db.String(50))  # 配种方式：自然交配、人工授精
    expected_delivery_date = db.Column(db.Date)
    actual_delivery_date = db.Column(db.Date)
    offspring_count = db.Column(db.Integer)  # 产仔数量
    offspring_healthy = db.Column(db.Integer)  # 健康仔数
    notes = db.Column(db.Text)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Breeding {self.livestock_id} {self.breeding_type}>'

class Vaccination(db.Model):
    __tablename__ = 'vaccination'
    
    id = db.Column(db.Integer, primary_key=True)
    livestock_id = db.Column(db.Integer, db.ForeignKey('livestock.id'), nullable=False)
    vaccine_name = db.Column(db.String(100), nullable=False)
    vaccine_batch = db.Column(db.String(50))
    manufacturer = db.Column(db.String(100))
    vaccination_date = db.Column(db.Date, nullable=False)
    next_vaccination_date = db.Column(db.Date)
    dosage = db.Column(db.Float)
    dosage_unit = db.Column(db.String(20), default='ml')
    vaccination_method = db.Column(db.String(50))  # 肌肉注射、皮下注射、口服等
    reaction = db.Column(db.Text)  # 接种反应
    notes = db.Column(db.Text)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Vaccination {self.livestock_id} {self.vaccine_name}>'

class Feeding(db.Model):
    __tablename__ = 'feeding'
    
    id = db.Column(db.Integer, primary_key=True)
    livestock_id = db.Column(db.Integer, db.ForeignKey('livestock.id'), nullable=False)
    feed_type = db.Column(db.String(100), nullable=False)  # 饲料类型
    feed_batch = db.Column(db.String(50))
    feed_date = db.Column(db.Date, nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), default='kg')
    feeding_time = db.Column(db.String(20))  # 早、中、晚
    notes = db.Column(db.Text)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Feeding {self.livestock_id} {self.feed_date}>'

class WeightRecord(db.Model):
    __tablename__ = 'weight_records'
    
    id = db.Column(db.Integer, primary_key=True)
    livestock_id = db.Column(db.Integer, db.ForeignKey('livestock.id'), nullable=False)
    weight = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), default='kg')
    record_date = db.Column(db.Date, nullable=False)
    notes = db.Column(db.Text)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<WeightRecord {self.livestock_id} {self.record_date} {self.weight}>'

class Alert(db.Model):
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    alert_type = db.Column(db.String(50), nullable=False)  # vaccination, delivery, weight, custom
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    alert_date = db.Column(db.Date, nullable=False)
    livestock_id = db.Column(db.Integer, db.ForeignKey('livestock.id'))
    is_read = db.Column(db.Boolean, default=False)
    priority = db.Column(db.String(20), default='normal')  # low, normal, high, urgent
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    livestock = db.relationship('Livestock', backref='alerts', lazy=True)
    
    def __repr__(self):
        return f'<Alert {self.alert_type} {self.title}>'

class Cost(db.Model):
    __tablename__ = 'costs'
    
    id = db.Column(db.Integer, primary_key=True)
    cost_type = db.Column(db.String(50), nullable=False)  # feed, vaccine, medicine, labor, equipment, other
    category = db.Column(db.String(100))
    item_name = db.Column(db.String(200), nullable=False)
    quantity = db.Column(db.Float, default=1.0)
    unit = db.Column(db.String(20))
    unit_price = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    cost_date = db.Column(db.Date, nullable=False)
    supplier = db.Column(db.String(200))
    invoice_number = db.Column(db.String(50))
    notes = db.Column(db.Text)
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Cost {self.cost_type} {self.item_name} {self.total_amount}>'
