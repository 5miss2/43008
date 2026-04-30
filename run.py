from app import create_app, db
from app.models import User, Livestock, Breeding, Vaccination, Feeding, WeightRecord, Alert, Cost
from flask_migrate import Migrate
from datetime import date

app = create_app('development')
migrate = Migrate(app, db)

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Livestock': Livestock,
        'Breeding': Breeding,
        'Vaccination': Vaccination,
        'Feeding': Feeding,
        'WeightRecord': WeightRecord,
        'Alert': Alert,
        'Cost': Cost
    }

@app.cli.command()
def init_db():
    db.create_all()
    print('数据库初始化完成！')
    
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@example.com',
            real_name='系统管理员',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('默认管理员账户已创建：')
        print('  用户名：admin')
        print('  密码：admin123')
        print('请登录后及时修改密码！')

@app.cli.command()
def seed_data():
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        print('请先运行 init_db 命令创建管理员账户')
        return
    
    sample_livestock = [
        {'tag_number': 'C001', 'name': '大牛一号', 'species': '牛', 'breed': '西门塔尔', 'gender': '公', 'birth_date': date(2023, 1, 15), 'birth_weight': 45.5, 'current_weight': 450.0, 'status': 'active', 'barn': 'A区', 'pen': 'A1'},
        {'tag_number': 'C002', 'name': '母牛二号', 'species': '牛', 'breed': '荷斯坦', 'gender': '母', 'birth_date': date(2023, 3, 20), 'birth_weight': 42.0, 'current_weight': 380.0, 'status': 'active', 'barn': 'A区', 'pen': 'A2'},
        {'tag_number': 'S001', 'name': '种猪一号', 'species': '猪', 'breed': '杜洛克', 'gender': '公', 'birth_date': date(2024, 1, 10), 'birth_weight': 1.5, 'current_weight': 120.0, 'status': 'active', 'barn': 'B区', 'pen': 'B1'},
        {'tag_number': 'S002', 'name': '母猪二号', 'species': '猪', 'breed': '长白', 'gender': '母', 'birth_date': date(2024, 2, 5), 'birth_weight': 1.3, 'current_weight': 100.0, 'status': 'active', 'barn': 'B区', 'pen': 'B2'},
        {'tag_number': 'Y001', 'name': '山羊一号', 'species': '羊', 'breed': '波尔山羊', 'gender': '公', 'birth_date': date(2024, 3, 1), 'birth_weight': 3.2, 'current_weight': 45.0, 'status': 'active', 'barn': 'C区', 'pen': 'C1'},
    ]
    
    for data in sample_livestock:
        existing = Livestock.query.filter_by(tag_number=data['tag_number']).first()
        if not existing:
            livestock = Livestock(**data, creator_id=admin.id)
            db.session.add(livestock)
    
    db.session.commit()
    print('示例数据已添加！')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
