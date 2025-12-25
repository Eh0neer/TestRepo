from superset.utils.core import get_user
from typing import Optional
from superset.jinja_context import safe_proxy
from functools import partial


def current_user_role() -> Optional[str]:
    if user := get_user():
        rls = []
        for role in user.roles:
            rls.append(str(role))

        return ','.join(rls)
    return None


addons_dict = {
    'current_user_role': partial(safe_proxy, current_user_role),
}