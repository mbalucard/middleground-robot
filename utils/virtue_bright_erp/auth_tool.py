"""
登录相关工具集
    - get_auth_data: 获取授权信息
    - change_organ: 切换机构
    - login_erp: 测试获取授权信息
"""
import json
import os
from typing import Optional
from utils.redis_link import RedisManager
from api.virtue_bright.auth import get_authorization, logout
from api.virtue_bright.infra import switch_organ, switch_system, get_organ_list
from utils.logger_manager import LoggerManager
from dotenv import load_dotenv

load_dotenv()
logger = LoggerManager.get_logger(name="auth_tool")

r_link = RedisManager()


async def get_auth_data(username: str, password: str) -> dict:
    """
    获取药德系统的授权信息
    Args:
        username: 用户名
        password: 密码
    Returns:
        dict: 授权信息
    """

    r = await r_link.get_client()

    key = f"auth_{username}"
    if await r.exists(key):
        data = await r.get(key)
        data = json.loads(data)
        data['auth']['expires_in'] = await r.ttl(key)
        return data
    else:
        auth = await get_authorization(username, password)
        if auth.get('auth'):
            await r.set(key, json.dumps(auth), ex=auth['auth']['expires_in'])
        return auth


async def logout_auth(
        username: str,
        authorization: str,
        tenant_id: Optional[int] = None):
    """
    退出登录
    Args:
        username: 用户名
        authorization: 授权信息
        tenant_id: 租户ID
    Returns:
        dict: 退出登录结果
    """
    r = await r_link.get_client()
    key = f"auth_{username}"
    if await r.exists(key):
        response = await logout(authorization, tenant_id)
        if response['ok']:
            await r.delete(key)
            return response
        else:
            return response
    else:
        return {"error": "用户未登录"}


async def change_organ(username: str, authorization: str, organ_id: int) -> dict:
    """
    切换机构
    Args:
        username: 用户名
        authorization: 授权信息
        organ_id: 节点ID, 与企业ID一一对应
    Returns:
        dict: 授权信息
    """
    r = await r_link.get_client()
    key = f"auth_{username}"
    if await r.exists(key):
        organ_data = await switch_organ(authorization, organ_id)
        if organ_data['ok']:
            auth_data = await r.get(key)
            auth_data = json.loads(auth_data)
            auth_data['currentStatus']['organId'] = organ_data['data']['organId']
            auth_data['currentStatus']['enterpriseId'] = organ_data['data']['enterpriseId']
            ttl = await r.ttl(key)
            await r.set(key, json.dumps(auth_data), ex=ttl)
            return auth_data
        else:
            return organ_data
    else:
        return {"error": "用户未登录"}


async def get_main_organ(
        authorization: str,
        tenant_id: Optional[int] = None) -> dict:
    """
    获取主机构列表
    Args:
        authorization: 授权信息
        tenant_id: 租户ID
    Returns:
        dict: 主机构列表
    """
    organ_response = await get_organ_list(authorization=authorization, tenant_id=tenant_id)
    if organ_response['ok']:
        organ_data = organ_response['data']
        organ_list = []
        for item in organ_data:
            item_dict = {
                "enterpriseId": item.get('enterpriseId'),
                "enterpriseName": item.get('enterpriseName'),
                "id": item.get('id'),
                "code": item.get('code'),
                "name": item.get('name'),
                "bizType": item.get('bizType'),  # 业务类型
                "typeName": item.get('typeName'),
            }
            organ_list.append(item_dict)
        return organ_list
    else:
        return {"error": "获取机构失败"}


async def login_erp(
    username: Optional(str) = None,
    password: Optional(str) = None,
    organ_id: Optional(str) = None,
):
    """
    测试获取授权信息
    Args:
        username: 用户名
        password: 密码
        organ_id: 机构ID
    Returns:
        dict: 授权信息
    """
    if username is None:
        username = os.getenv("TEST_USERNAME")
    if password is None:
        password = os.getenv("TEST_PASSWORD")
    # if organ_id is None:
    #     organ_id = os.getenv("TEST_ORGAN_ID")

    auth = await get_auth_data(username, password)
    authorization = auth.get("auth").get("authorization")
    resource = auth.get("resource")
    current_status = auth.get("currentStatus")
    tenant_id = current_status.get("tenantId")
    # 切换至ERP系统
    if current_status.get("systemId") != 1:
        response = await switch_system(authorization)
        if response['ok']:
            out_mes = await logout_auth(
                username=username,
                authorization=authorization,
                tenant_id=current_status.get("tenantId")
            )
            logger.info(f"退出日志信息:{out_mes}")
            auth = await get_auth_data(username, password)
            authorization = auth.get("auth").get("authorization")
            current_status = auth.get("currentStatus")
        else:
            logger.error(f"切换系统失败,mes:{response}")

    # 切换至指定机构
    if not organ_id:
        organ_list = await get_main_organ(
            authorization=authorization,
            tenant_id=tenant_id
        )
        if isinstance(organ_list, list) and organ_list:
            organ_ids = [item.get("id")
                         for item in organ_list if item.get("bizType") == 2]
            if organ_ids:
                organ_id = int(organ_ids[0])

    if current_status.get("organId") != organ_id:
        if organ_id in resource.get("organIds"):
            response = await change_organ(username, authorization, organ_id)
            logger.info(f"切换机构成功,mes:{response}")
            authorization = response.get("auth").get("authorization")
            current_status = response.get("currentStatus")
            resource = response.get("resource")
        else:
            logger.error(f"用户ERP系统资源中不存在该机构ID,mes:{organ_id}")
    return {
        "authorization": authorization,
        "currentStatus": current_status,
        "resource": resource,
    }

if __name__ == "__main__":
    import asyncio

    data = asyncio.run(login_erp())
    print("data:", data)
