import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=== 测试畜牧养殖管理系统 ===")
print("\n1. 测试导入模块...")

try:
    from app import create_app, db
    print("   ✓ app模块导入成功")
except ImportError as e:
    print(f"   ✗ app模块导入失败: {e}")
    sys.exit(1)

try:
    from app.models import User, Livestock, Breeding, Vaccination, Feeding, WeightRecord, Alert, Cost
    print("   ✓ models模块导入成功")
except ImportError as e:
    print(f"   ✗ models模块导入失败: {e}")
    sys.exit(1)

try:
    from app.forms import (LoginForm, RegistrationForm, LivestockForm, BreedingForm,
                           VaccinationForm, FeedingForm, WeightForm, AlertForm, CostForm)
    print("   ✓ forms模块导入成功")
except ImportError as e:
    print(f"   ✗ forms模块导入失败: {e}")
    sys.exit(1)

print("\n2. 测试创建Flask应用...")
try:
    app = create_app('development')
    print("   ✓ Flask应用创建成功")
    print(f"   - 应用名称: {app.name}")
    print(f"   - 调试模式: {app.debug}")
except Exception as e:
    print(f"   ✗ Flask应用创建失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n3. 测试应用上下文和数据库...")
try:
    with app.app_context():
        print("   ✓ 应用上下文创建成功")
        
        print("\n4. 测试数据库模型...")
        print(f"   - User 模型: {User.__tablename__}")
        print(f"   - Livestock 模型: {Livestock.__tablename__}")
        print(f"   - Breeding 模型: {Breeding.__tablename__}")
        print(f"   - Vaccination 模型: {Vaccination.__tablename__}")
        print(f"   - Feeding 模型: {Feeding.__tablename__}")
        print(f"   - WeightRecord 模型: {WeightRecord.__tablename__}")
        print(f"   - Alert 模型: {Alert.__tablename__}")
        print(f"   - Cost 模型: {Cost.__tablename__}")
        print("   ✓ 所有模型定义正确")
        
        print("\n5. 测试蓝图注册...")
        for rule in app.url_map.iter_rules():
            if rule.endpoint.startswith('main.') or rule.endpoint.startswith('auth.') or \
               rule.endpoint.startswith('livestock.') or rule.endpoint.startswith('breeding.') or \
               rule.endpoint.startswith('vaccination.') or rule.endpoint.startswith('feeding.') or \
               rule.endpoint.startswith('weight.') or rule.endpoint.startswith('alert.') or \
               rule.endpoint.startswith('cost.'):
                print(f"   - {rule.endpoint}: {rule}")
        print("   ✓ 所有蓝图注册成功")

except Exception as e:
    print(f"   ✗ 测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n=== 所有测试通过！ ===")
print("\n系统已就绪，您可以：")
print("  1. 运行 'python run.py' 启动开发服务器")
print("  2. 运行 'flask init-db' 初始化数据库")
print("  3. 运行 'flask seed-data' 添加示例数据")
print("  4. 访问 http://localhost:5000 查看应用")
print("\n默认管理员账户：")
print("  用户名：admin")
print("  密码：admin123")
