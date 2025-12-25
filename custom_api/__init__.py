# Set up max age of session to 24 hours
def make_session_permanent():
    from flask import session
    '''
    Enable maxAge for the cookie 'session'
    '''
    session.permanent = True


def flask_app_mutator(app):
    from flask import Flask, redirect, url_for, session
    from superset import appbuilder

    from superset.custom_api.acn_api import ReportsApi
    from superset.custom_api.orders_api import OrdersApi

    with app.app_context():
        appbuilder.add_api(ReportsApi)
        appbuilder.add_api(OrdersApi)

        app.before_request_funcs.setdefault(None, []).append(make_session_permanent)

