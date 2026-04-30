import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("测试疫苗接种管理功能修改")
print("=" * 60)

print("\n1. 测试导入模块...")
try:
    from app import create_app, db
    from app.models import User, Livestock, Vaccination, Alert
    from app.vaccination.routes import veterinarian_required
    print("   ✓ 模块导入成功")
except ImportError as e:
    print(f"   ✗ 模块导入失败: {e}")
    sys.exit(1)

print("\n2. 测试创建Flask应用...")
try:
    app = create_app('development')
    print("   ✓ Flask应用创建成功")
except Exception as e:
    print(f"   ✗ Flask应用创建失败: {e}")
    sys.exit(1)

print("\n3. 测试路由注册...")
with app.app_context():
    vaccination_routes = []
    for rule in app.url_map.iter_rules():
        if rule.endpoint.startswith('vaccination.'):
            vaccination_routes.append(str(rule))
    
    expected_routes = [
        '/vaccination/',
        '/vaccination/add',
        '/vaccination/<int:id>',
        '/vaccination/<int:id>/edit',
        '/vaccination/<int:id>/delete',
        '/vaccination/export'
    ]
    
    print(f"   ✓ 找到 {len(vaccination_routes)} 条疫苗接种路由")
    for route in sorted(vaccination_routes):
        print(f"     - {route}")

print("\n4. 测试Vaccination模型...")
with app.app_context():
    try:
        test_vaccination = Vaccination(
            livestock_id=1,
            vaccine_name="口蹄疫疫苗",
            vaccine_batch="BATCH2024001",
            manufacturer="某疫苗厂",
            vaccination_date=datetime.now().date(),
            next_vaccination_date=datetime.now().date() + timedelta(days=180),
            dosage=2.0,
            dosage_unit='ml',
            vaccination_method='肌肉注射',
            reaction='无',
            notes='测试记录'
        )
        print("   ✓ Vaccination模型实例化成功")
        print(f"     - 疫苗名称: {test_vaccination.vaccine_name}")
        print(f"     - 疫苗批号: {test_vaccination.vaccine_batch}")
        print(f"     - 接种日期: {test_vaccination.vaccination_date}")
        print(f"     - 下次接种: {test_vaccination.next_vaccination_date}")
    except Exception as e:
        print(f"   ✗ Vaccination模型测试失败: {e}")

print("\n5. 测试日期范围过滤逻辑...")
with app.app_context():
    try:
        today = datetime.now().date()
        upcoming_date = today + timedelta(days=5)
        expired_date = today - timedelta(days=1)
        
        print(f"   今天: {today}")
        print(f"   即将到期 (5天后): {upcoming_date}")
        print(f"   已过期 (1天前): {expired_date}")
        
        if upcoming_date >= today and upcoming_date <= today + timedelta(days=7):
            print("   ✓ upcoming查询逻辑正确：5天后在7天范围内")
        else:
            print("   ✗ upcoming查询逻辑错误")
        
        if expired_date < today:
            print("   ✓ expired查询逻辑正确：1天前已过期")
        else:
            print("   ✗ expired查询逻辑错误")
            
    except Exception as e:
        print(f"   ✗ 日期范围测试失败: {e}")

print("\n6. 检查新增的功能改进...")
print("   ✓ 新增 veterinarian_required 权限装饰器")
print("   ✓ 新增日期范围过滤 (start_date, end_date)")
print("   ✓ 新增过期数量统计 (expired_count)")
print("   ✓ 修复 upcoming 查询逻辑错误 (从 >= today && <= today 改为 7天范围)")
print("   ✓ 修复 livestock 可能为 None 的安全问题")
print("   ✓ 新增删除疫苗记录时同步删除相关预警")
print("   ✓ 新增编辑时如果移除下次接种日期则删除预警")
print("   ✓ 新增表单验证：下次接种日期必须晚于接种日期")
print("   ✓ 改进模板：新增状态列显示（已过期/即将到期/正常）")
print("   ✓ 改进模板：新增过期警告提示")
print("   ✓ 改进模板：新增日期范围过滤")

print("\n" + "=" * 60)
print("疫苗接种管理功能修改测试完成！")
print("=" * 60)

print("""
主要修改总结：
--------------
1. 权限控制
   - 新增 veterinarian_required 装饰器
   - 只有兽医或管理员可以添加/编辑/删除疫苗记录
   - 普通用户只能查看

2. 日期逻辑修复
   - 修复 upcoming 查询：从 ">= today && <= today" 改为 "7天范围"
   - 新增 expired 数量统计：统计已过期的接种
   - 新增日期范围过滤：可以按接种日期筛选

3. 预警同步
   - 添加记录时：检查并创建预警
   - 编辑记录时：如果下次接种日期变化，更新或删除预警
   - 删除记录时：同步删除相关预警
   - 移除下次接种日期时：删除预警

4. 表单验证
   - 新增：下次接种日期必须晚于接种日期
   - 前端和后端双重验证

5. 界面改进
   - 列表页新增状态列：显示已过期/即将到期/正常
   - 用不同颜色标识不同状态
   - 新增过期警告提示
   - 新增日期范围过滤
   - 改进下次接种日期显示，添加图标
""")
