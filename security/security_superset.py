import requests
from flask import redirect, g, flash, request
from flask_appbuilder.security.views import AuthDBView
from superset.security import SupersetSecurityManager
from flask_appbuilder.security.views import expose
from flask_login import login_user, logout_user
from superset.security_tusur.tusur_user import TusurUser
import hashlib

import secrets
import string

TUSUR_PROFILE_URL_LOGIN = 'https://profile.tusur.ru/users/sign_in?redirect_url=https://bi.tusur.ru/'
TUSUR_PROFILE_URL_LOGOUT = 'https://profile.tusur.ru/users/sign_out'
TUSUR_PLUG_URL = 'https://tusur.ru/404'


class CustomAuthDBView(AuthDBView):
    login_template = 'appbuilder/general/security/login_db.html'

    @expose('/login/', methods=['GET', 'POST'])
    def login(self):

        # Обеспечение доступа к стандартной форме логирования Superset
        if request.cookies.get('_admin_console'):
            h = hashlib.sha256(request.cookies.get('_admin_console').encode('utf8'))
            if h.hexdigest() == 'd825fa3e96319445476dbc1352cc85ad995ed00b85228590628d3c519e464b06':
                return super(CustomAuthDBView, self).login()

        if g.user is not None and g.user.is_authenticated:
            return redirect(self.appbuilder.get_url_for_index)

        if request.cookies.get('_session_id'):
            session_id = request.cookies.get('_session_id')

            # Получение данных о пользователе profile.tusur.ru
            user_tusur = TusurUser(session_id)

            # Проверка имеет ли пользователь активную сессию на profile.tusur.ru
            if user_tusur.profile_id is None:
                return redirect(TUSUR_PROFILE_URL_LOGIN)

            # Поиск пользователя среди зарегистрированных сотрудников
            user = self.appbuilder.sm.find_user(username=user_tusur.profile_id)

            # Проверка является ли пользователь сотрудником
            if user_tusur.directory_id is not None:
                # Проверка на наличие у пользователя новых ролей для системы
                new_roles = [role for role in user_tusur.roles if not self.appbuilder.sm.find_role(role)]

                # Добавление новых ролей в систему
                for role in new_roles:
                    self.appbuilder.sm.add_role(role)

                # Регистрация нового пользователя
                if user is None:
                    # Генерация пароля для нового пользователя
                    alphabet = string.ascii_letters + string.digits
                    password = ''.join(secrets.choice(alphabet) for i in range(12))

                    self.appbuilder.sm.add_user(
                        username=user_tusur.profile_id,
                        first_name=user_tusur.first_name,
                        last_name=user_tusur.last_name,
                        email=user_tusur.email,
                        role=self.appbuilder.sm.find_role('Gamma'),
                        password=password
                    )

                    user = self.appbuilder.sm.find_user(username=user_tusur.profile_id)

                # Обновление данных пользователя
                user.first_name = user_tusur.first_name
                user.last_name = user_tusur.last_name
                user.email = user_tusur.email

                update_roles = ([role for role in user.roles if 'авт.' not in str(role)] +
                                [self.appbuilder.sm.find_role(role) for role in user_tusur.roles])

                user.roles = update_roles
                user.active = True
                self.appbuilder.sm.update_user(user)

                login_user(user, remember=False)

                return redirect(self.appbuilder.get_url_for_index)
            else:
                # Пользователь не является сотрудником
                # Перенаправляем на заглушку

                if user is not None:
                    user.active = False
                    self.appbuilder.sm.update_user(user)

                return redirect(TUSUR_PLUG_URL)
        else:
            return redirect(TUSUR_PROFILE_URL_LOGIN)

    @expose('/logout/')
    def logout(self):
        session_id = request.cookies.get('_session_id')
        headers = {'Cookie': f'_session_id={session_id}'}
        requests.delete(TUSUR_PROFILE_URL_LOGOUT, headers=headers)
        logout_user()
        return redirect(TUSUR_PROFILE_URL_LOGIN)


class CustomSecurityManager(SupersetSecurityManager):
    authdbview = CustomAuthDBView

    def __init__(self, appbuilder):
        super(CustomSecurityManager, self).__init__(appbuilder)
