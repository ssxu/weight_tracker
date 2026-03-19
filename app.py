from flask import Flask, render_template, request, jsonify, session, g
import sqlite3
from datetime import datetime, timedelta
from calendar import monthrange
import os
import hashlib
import functools
import secrets
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()

app = Flask(__name__)

# 数据目录（可配置，默认在应用目录下）
DATA_DIR = os.environ.get('DATA_DIR', os.path.join(os.path.dirname(__file__), 'data'))

# 如果是在 Docker 中运行且 DATA_DIR 未设置，使用 /app/data
if not os.environ.get('DATA_DIR') and os.path.exists('/app/data'):
    DATA_DIR = '/app/data'

# 确保数据目录存在
os.makedirs(DATA_DIR, exist_ok=True)

# 使用环境变量中的固定密钥，或生成一个新密钥并保存
SECRET_KEY_FILE = os.path.join(DATA_DIR, '.secret_key')
if os.path.exists(SECRET_KEY_FILE):
    with open(SECRET_KEY_FILE, 'r') as f:
        app.secret_key = f.read().strip()
else:
    secret_key = secrets.token_hex(24)
    with open(SECRET_KEY_FILE, 'w') as f:
        f.write(secret_key)
    app.secret_key = secret_key

# Session 配置
app.config['SESSION_COOKIE_SECURE'] = False  # 开发环境设为 False，生产环境用 HTTPS 时设为 True
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)

DB_PATH = os.path.join(DATA_DIR, 'weight_tracker.db')

# 允许访问的用户名列表（从 .env 文件或环境变量读取）
# 在 .env 文件中设置：ALLOWED_USERS="admin,user1,test"
ALLOWED_USERS = os.environ.get('ALLOWED_USERS', '').split(',')

def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """初始化数据库表"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 创建用户表（存储用户名和加密后的密码）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建记录表（添加 version 字段用于乐观锁）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS weight_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            day INTEGER NOT NULL,
            morning_food TEXT,
            noon_food TEXT,
            evening_food TEXT,
            note TEXT,
            weight_morning REAL,
            weight_noon REAL,
            weight_evening REAL,
            version INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            UNIQUE(user_id, year, month, day)
        )
    ''')
    
    conn.commit()
    conn.close()

def hash_password(password):
    """使用 SHA-256 对密码进行哈希加密"""
    return hashlib.sha256(password.encode()).hexdigest()

def get_user_by_username(username):
    """根据用户名获取用户信息"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def create_user(username, password_hash):
    """创建新用户"""
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO users (username, password_hash) 
            VALUES (?, ?)
        ''', (username, password_hash))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        conn.close()
        return None

def update_user_password(user_id, password_hash):
    """更新用户密码"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE users 
        SET password_hash = ?, updated_at = CURRENT_TIMESTAMP 
        WHERE id = ?
    ''', (password_hash, user_id))
    conn.commit()
    conn.close()

def login_required(f):
    """登录验证装饰器"""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': '未登录', 'need_login': True}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """主页面 - 如果已登录则显示主界面，否则显示登录页"""
    if 'user_id' in session:
        now = datetime.now()
        return render_template('index.html', current_year=now.year, current_month=now.month, logged_in=True)
    else:
        return render_template('login.html')

@app.route('/login')
def login_page():
    """登录页面"""
    return render_template('login.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    """处理登录请求"""
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'success': False, 'error': '用户名和密码不能为空'})
    
    # 检查用户名是否在白名单中
    if ALLOWED_USERS and username not in ALLOWED_USERS:
        return jsonify({'success': False, 'error': '该用户名未被授权访问系统'})
    
    # 查找用户
    user = get_user_by_username(username)
    
    if user is None:
        # 第一次登录：创建用户并设置初始密码
        password_hash = hash_password(password)
        user_id = create_user(username, password_hash)
        
        if user_id is None:
            return jsonify({'success': False, 'error': '创建用户失败'})
        
        # 设置会话
        session['user_id'] = user_id
        session['username'] = username
        
        return jsonify({
            'success': True, 
            'message': '登录成功（首次登录，已自动创建账户）',
            'is_first_login': True
        })
    else:
        # 非首次登录：验证密码
        password_hash = hash_password(password)
        if user['password_hash'] != password_hash:
            return jsonify({'success': False, 'error': '密码错误'})
        
        # 设置会话
        session['user_id'] = user['id']
        session['username'] = username
        
        return jsonify({
            'success': True, 
            'message': '登录成功',
            'is_first_login': False
        })

@app.route('/api/logout', methods=['POST'])
def api_logout():
    """处理登出请求"""
    session.clear()
    return jsonify({'success': True, 'message': '已退出登录'})

@app.route('/api/change_password', methods=['POST'])
@login_required
def change_password():
    """修改密码"""
    data = request.json
    user_id = session['user_id']
    
    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')
    
    if not old_password or not new_password:
        return jsonify({'success': False, 'error': '请输入旧密码和新密码'})
    
    if len(new_password) < 6:
        return jsonify({'success': False, 'error': '新密码长度不能少于 6 位'})
    
    # 验证旧密码
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT password_hash FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'success': False, 'error': '用户不存在'})
    
    old_password_hash = hash_password(old_password)
    if user['password_hash'] != old_password_hash:
        conn.close()
        return jsonify({'success': False, 'error': '旧密码错误'})
    
    # 更新密码
    new_password_hash = hash_password(new_password)
    update_user_password(user_id, new_password_hash)
    conn.close()
    
    return jsonify({'success': True, 'message': '密码修改成功'})

@app.route('/api/check_auth')
def check_auth():
    """检查登录状态"""
    if 'user_id' in session:
        return jsonify({
            'logged_in': True,
            'username': session.get('username')
        })
    else:
        return jsonify({'logged_in': False})

@app.route('/api/records/<int:year>/<int:month>', methods=['GET'])
@login_required
def get_records(year, month):
    """获取指定年月的所有记录"""
    user_id = session['user_id']
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM weight_records 
        WHERE user_id = ? AND year = ? AND month = ?
        ORDER BY day ASC
    ''', (user_id, year, month))
    
    records = {row['day']: dict(row) for row in cursor.fetchall()}
    conn.close()
    
    # 获取该月的天数
    days_in_month = monthrange(year, month)[1]
    
    return jsonify({
        'records': records,
        'days_in_month': days_in_month
    })

@app.route('/api/record', methods=['POST'])
@login_required
def save_record():
    """保存或更新单条记录（带版本校验）"""
    data = request.json
    user_id = session['user_id']
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # 检查是否有版本冲突
        cursor.execute('''
            SELECT version, updated_at FROM weight_records 
            WHERE user_id = ? AND year = ? AND month = ? AND day = ?
        ''', (user_id, data['year'], data['month'], data['day']))
        
        existing_record = cursor.fetchone()
        client_version = data.get('version', 0)
        
        if existing_record:
            server_version = existing_record['version']
            server_updated_at = existing_record['updated_at']
            
            # 如果客户端版本与服务器版本不一致，说明有冲突
            if client_version != server_version:
                # 获取服务器最新数据
                cursor.execute('''
                    SELECT * FROM weight_records 
                    WHERE user_id = ? AND year = ? AND month = ? AND day = ?
                ''', (user_id, data['year'], data['month'], data['day']))
                
                latest_record = cursor.fetchone()
                
                conn.close()
                return jsonify({
                    'success': False,
                    'conflict': True,
                    'error': '数据已被其他设备修改',
                    'latest_data': dict(latest_record)
                }), 409
        
        # 版本一致，执行更新（版本号 +1）
        cursor.execute('''
            INSERT INTO weight_records 
            (user_id, year, month, day, morning_food, noon_food, evening_food, note, 
             weight_morning, weight_noon, weight_evening, version, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, year, month, day) DO UPDATE SET
            morning_food = excluded.morning_food,
            noon_food = excluded.noon_food,
            evening_food = excluded.evening_food,
            note = excluded.note,
            weight_morning = excluded.weight_morning,
            weight_noon = excluded.weight_noon,
            weight_evening = excluded.weight_evening,
            version = weight_records.version + 1,
            updated_at = CURRENT_TIMESTAMP
        ''', (
            user_id,
            data['year'],
            data['month'],
            data['day'],
            data.get('morning_food', ''),
            data.get('noon_food', ''),
            data.get('evening_food', ''),
            data.get('note', ''),
            data.get('weight_morning'),
            data.get('weight_noon'),
            data.get('weight_evening'),
            client_version
        ))
        
        conn.commit()
        
        # 返回更新后的版本号
        cursor.execute('''
            SELECT version FROM weight_records 
            WHERE user_id = ? AND year = ? AND month = ? AND day = ?
        ''', (user_id, data['year'], data['month'], data['day']))
        
        new_version = cursor.fetchone()['version']
        
        return jsonify({'success': True, 'version': new_version})
    
    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500
    
    finally:
        conn.close()

@app.route('/api/save_all', methods=['POST'])
@login_required
def save_all_records():
    """批量保存所有记录（手动保存按钮，带版本校验）"""
    data = request.json
    records = data.get('records', [])
    user_id = session['user_id']
    
    conn = get_db()
    cursor = conn.cursor()
    
    conflicts = []
    
    try:
        for record in records:
            client_version = record.get('version', 0)
            
            # 检查版本冲突
            cursor.execute('''
                SELECT version FROM weight_records 
                WHERE user_id = ? AND year = ? AND month = ? AND day = ?
            ''', (user_id, record['year'], record['month'], record['day']))
            
            existing = cursor.fetchone()
            
            if existing and existing['version'] != client_version:
                # 记录冲突，但不中断其他记录
                conflicts.append({
                    'day': record['day'],
                    'server_version': existing['version'],
                    'client_version': client_version
                })
                continue
            
            # 版本一致或无冲突，执行更新
            cursor.execute('''
                INSERT INTO weight_records 
                (user_id, year, month, day, morning_food, noon_food, evening_food, note, 
                 weight_morning, weight_noon, weight_evening, version, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, year, month, day) DO UPDATE SET
                morning_food = excluded.morning_food,
                noon_food = excluded.noon_food,
                evening_food = excluded.evening_food,
                note = excluded.note,
                weight_morning = excluded.weight_morning,
                weight_noon = excluded.weight_noon,
                weight_evening = excluded.weight_evening,
                version = weight_records.version + 1,
                updated_at = CURRENT_TIMESTAMP
            ''', (
                user_id,
                record['year'],
                record['month'],
                record['day'],
                record.get('morning_food', ''),
                record.get('noon_food', ''),
                record.get('evening_food', ''),
                record.get('note', ''),
                record.get('weight_morning'),
                record.get('weight_noon'),
                record.get('weight_evening'),
                client_version
            ))
        
        conn.commit()
        
        if conflicts:
            return jsonify({
                'success': True,
                'has_conflicts': True,
                'conflicts': conflicts,
                'message': f'部分记录存在冲突，{len(conflicts)} 条记录未保存'
            })
        
        return jsonify({'success': True, 'message': '保存成功'})
    
    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500
    
    finally:
        conn.close()

if __name__ == '__main__':
    init_db()
    print("=" * 50)
    print("小记录系统启动")
    print("=" * 50)
    print(f"数据目录：{DATA_DIR}")
    if ALLOWED_USERS and ALLOWED_USERS[0]:
        print(f"允许访问的用户：{', '.join(ALLOWED_USERS)}")
    else:
        print("警告：未设置 ALLOWED_USERS，任何人都可以注册登录！")
        print("部署时请设置环境变量：export ALLOWED_USERS=\"user1,user2\"")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5003)
