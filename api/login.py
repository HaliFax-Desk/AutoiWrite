"""
登录认证模块 — 使用 Cookie 方式维持登录态

进度说明：
  初期尝试逆向 SSO 登录（sso.unipus.cn），发现前端 JS 对账密做了 AES/hex 加密，
  逆向成本高。最终选择 Cookie 认证方案：用户从浏览器复制 Cookie，程序直接复用。
  
  最初以为需要 jwt（HttpOnly JWT Token），经实测发现仅需 5 个 Cookie：
  SSOExpireTime, Y1vJ4IdorMglXdNk, AFsyuFERGolRTTwfegrggT, iWSsiD, sajssdk_2015_cross_new_user。
  jwt 在后端可能仅用作 SSO 跳转的中间态，iWrite 自身的 Session 机制不依赖它。

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
from log.log import Log

login_log = Log('login')


def init_session(session, public_info):
    """
    用 Cookie 初始化 requests.Session 的头信息。
    
    设置四个关键 Header：
      - Cookie: 完整的 Cookie 字符串（含 5 个键值对）
      - User-Agent: 模拟 Chrome 浏览器
      - Referer / Origin: iWrite 域名（防 CORS/CSRF 拦截）
    
    注意：iWSsiD 的值必须保留双引号，否则服务端校验失败。
    """
    login_log.logger.info("初始化 Cookie 认证...")
    session.headers.update({
        "Cookie": public_info.cookie,
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0.0.0 Safari/537.36",
        "Referer": "https://iwrite.unipus.cn/",
        "Origin": "https://iwrite.unipus.cn",
    })
    login_log.logger.info("Cookie 认证初始化完成")
