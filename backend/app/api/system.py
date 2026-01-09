from flask import request, current_app
from flask_jwt_extended import jwt_required, current_user
from . import api
from .utils import success, error
from .. import db
from ..models import User, Role, UserType
from ..decorators import admin_required
from ..email import send_email
from sqlalchemy import func

@api.route('/system/user/list', methods=['GET'])
@jwt_required()
def list_user():
    page = request.args.get('pageNum', 1, type=int)
    per_page = request.args.get('pageSize', 10, type=int)
    username = request.args.get('userName')
    status = request.args.get('status')
    user_type_id = request.args.get('userTypeId')
    
    query = User.query
    if username:
        query = query.filter(User.username.ilike(f'%{username}%'))
    
    if status:
        # Support both legacy 0/1 and new string status
        if status == '0': status = 'approved'
        elif status == '1': status = 'pending'
        query = query.filter(User.status == status)
        
    if user_type_id:
        query = query.filter(User.user_type_id == user_type_id)
    
    # Only list common users (role.default == True)
    query = query.join(Role, User.role_id == Role.id).filter(Role.default == True)
        
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False)
    
    return success({
        'total': pagination.total,
        'rows': [u.to_dict() for u in pagination.items],
    })

@api.route('/system/user/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    user = User.query.get_or_404(user_id)
    roles = Role.query.all()
    roles_data = [{'roleId': r.id, 'roleName': r.name} for r in roles]
    
    return success({
        'data': user.to_dict(),
        'roleIds': [user.role_id] if user.role_id else [],
        'roles': roles_data
    })

@api.route('/system/user', methods=['POST'])
@jwt_required()
@admin_required
def add_user():
    return error('不支持新增用户', 403)

@api.route('/system/user', methods=['PUT'])
@jwt_required()
@admin_required
def update_user():
    data = request.json
    user_id = data.get('userId')
    user = User.query.get_or_404(user_id)
    
    # username/email immutable
    
    if 'status' in data:
        raw_status = data['status']
        if raw_status == '0': user.status = 'approved'
        elif raw_status == '1': user.status = 'pending'
        else: user.status = raw_status

    if 'userTypeId' in data:
        user.user_type_id = data['userTypeId']
    
    # Ignore role updates entirely (roles are not editable)
            
    db.session.commit()
    return success(msg='修改成功')

@api.route('/system/user/batch-type', methods=['PUT'])
@jwt_required()
@admin_required
def batch_update_user_type():
    data = request.json or {}
    user_ids = data.get('userIds') or []
    user_type_id = data.get('userTypeId')
    if not user_ids or user_type_id is None:
        return error('请提供用户ID列表与目标分组ID', 400)
    try:
        User.query.filter(User.id.in_(user_ids)).update(
            {User.user_type_id: user_type_id}, synchronize_session=False
        )
        db.session.commit()
        return success(msg='批量修改分组成功')
    except Exception as e:
        db.session.rollback()
        return error('批量修改失败', 500)

@api.route('/system/user/<int:user_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_user(user_id):
    user = User.query.get(user_id)
    if user:
        db.session.delete(user)
        db.session.commit()
    return success()

@api.route('/system/user/profile', methods=['GET'])
@jwt_required()
def get_user_profile():
    user = current_user
    role_group = user.role.name if user.role else ""
    return success({
        'data': user.to_dict(),
        'roleGroup': role_group,
        'postGroup': ""
    })

@api.route('/system/user/profile', methods=['PUT'])
@jwt_required()
def update_user_profile():
    data = request.json
    user = current_user
    # username/email immutable
    db.session.commit()
    return success()

@api.route('/system/user/changeStatus', methods=['PUT'])
@jwt_required()
@admin_required
def change_user_status():
    data = request.json
    user_id = data.get('userId')
    status = data.get('status')
    user = User.query.get_or_404(user_id)
    
    if status == '0' or status == 'approved':
        user.status = 'approved'
        try:
            frontend_url = current_app.config.get('FRONTEND_URL', 'http://localhost')
            login_url = f"{frontend_url}/login"
            send_email(user.email, '账号审核通过', 'auth/email/approved', user=user, login_url=login_url)
        except Exception as e:
            current_app.logger.error(f"Failed to send email: {e}")
    else:
        user.status = 'rejected'
    db.session.commit()
    return success()

# --- User Type Management ---
@api.route('/system/usertype/list', methods=['GET'])
@jwt_required()
def list_user_type():
    rows = db.session.query(
        UserType,
        func.count(User.id).label('user_count')
    ).outerjoin(User, User.user_type_id == UserType.id).group_by(UserType.id).all()
    data = []
    for ut, user_count in rows:
        item = ut.to_dict()
        item['user_count'] = int(user_count or 0)
        data.append(item)
    return success(data)

@api.route('/system/usertype', methods=['POST'])
@jwt_required()
@admin_required
def add_user_type():
    data = request.json
    if UserType.query.filter_by(name=data.get('name')).first():
        return error('分组名称已存在', 400)
    
    ut = UserType(name=data.get('name'))
    db.session.add(ut)
    db.session.commit()
    return success(msg='新增成功')

@api.route('/system/usertype', methods=['PUT'])
@jwt_required()
@admin_required
def update_user_type():
    data = request.json
    ut = UserType.query.get_or_404(data.get('id'))
    if 'name' in data and data['name'] != ut.name:
        if UserType.query.filter_by(name=data['name']).first():
            return error('分组名称已存在', 400)
        ut.name = data['name']
    if 'description' in data:
        ut.description = data['description']
    db.session.commit()
    return success(msg='修改成功')

@api.route('/system/usertype/<int:type_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_user_type(type_id):
    ut = UserType.query.get_or_404(type_id)
    if ut.users.count() > 0:
        return error('该分组下还有用户，无法删除', 400)
    db.session.delete(ut)
    db.session.commit()
    return success(msg='删除成功')


@api.route('/system/dept/treeselect', methods=['GET'])
@jwt_required()
def dept_treeselect():
    return success([{
        'id': 100,
        'label': 'Flask Exampy',
        'children': []
    }])
