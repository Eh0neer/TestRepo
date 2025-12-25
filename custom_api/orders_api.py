from superset.views.base_api import BaseSupersetApi
from superset.custom_api.s3_core import S3Client

from flask_appbuilder.api import expose, rison
from flask import make_response, Response, render_template_string

from psycopg2.extras import RealDictCursor
import psycopg2

from dotenv import load_dotenv

import datetime
import pdfkit
import json
import requests

import os

DECLENSION_FIO_URL = 'https://directory.tusur.ru/api/persons/declension/'

dotenv_path = os.path.join('superset', 'custom_api', '.env-api')
load_dotenv(dotenv_path)


class OrdersApi(BaseSupersetApi):
    resource_name = 'orders'
    include_route_methods = {"enrolled_order"}

    @rison()
    @expose('/enrolled_order', methods=('GET',))
    def enrolled_order(self, **kwargs):
        def get_template_and_query():
            s3_client = S3Client(
                access_key=os.getenv('access_key'),
                secret_key=os.getenv('secret_key'),
                endpoint_url=os.getenv('endpoint_url'),
                bucket_name='order-enrolled'
            )
            return {
                'template': s3_client.get_file('template.html').decode("utf-8"),
                'query': s3_client.get_file('query.sql').decode("utf-8")
            }

        def declension_fio(last_name, first_name, second_name, case):
            if second_name is not None:
                url = f'{DECLENSION_FIO_URL}{last_name} {first_name} {second_name}'
            else:
                url = f'{DECLENSION_FIO_URL}{last_name} {first_name}'
            res = requests.get(url,
                               params={'case': case})
            return res.json().get('case_result')

        def format_person_dict(person_data: dict):
            person_data['case'] = 'accusative'
            person_data['fio'] = declension_fio(
                last_name=person_data['last_name'],
                first_name=person_data['first_name'],
                second_name=person_data['second_name'],
                case=person_data['case']
            )
            person_data['male_pass'] = 'прошедшего' if person_data['gender'] == 'male' else 'прошедшую'
            date: datetime.date = person_data['order_date']
            person_data['original_order_date'] = date
            months = {
                1: 'января',
                2: 'февраля',
                3: 'марта',
                4: 'апреля',
                5: 'мая',
                6: 'июня',
                7: 'июля',
                8: 'августа',
                9: 'сентября',
                10: 'октября',
                11: 'ноября',
                12: 'декабря'}
            education_levels = {
                'М': 'магистратуры',
                'А': 'аспирантуры',
                'С': 'специалитета',
                'Б': 'бакалавриата',
            }
            type_fins = {
                'Бюджет': 'за счет средств федерального бюджета',
                'ПВЗ': 'по договорам об оказании платных образовательных услуг'
            }
            form_studies = {
                'Очная': 'очной',
                'Заочная': 'заочной',
                'Очно-заочная': 'очно-заочной',
            }
            person_data['order_date'] = f'{date.day} {months.get(date.month)} {date.year} г.'
            person_data['education_level'] = education_levels.get(person_data['education_level'])
            person_data['type_fin'] = type_fins.get(person_data['type_fin'])
            person_data['form_study'] = form_studies.get(person_data['form_study'])
            return person_data

        def get_data_by_email_snils(person_email, person_snils):
            with psycopg2.connect(
                    dbname=os.getenv('DATABASE_RECEPTION_COMPANY'),
                    user=os.getenv('USER_RECEPTION_COMPANY'),
                    password=os.getenv('PASSWORD_RECEPTION_COMPANY'),
                    host=os.getenv('HOST_POSTGRES')
            ) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    data = None
                    if snils is not None:
                        cursor.execute(query + f" where be.snils = '{person_snils}'")
                        data = cursor.fetchone()

                    if data is None and email is not None:
                        cursor.execute(query + f" where be.email = '{person_email}'")
                        data = cursor.fetchone()

                    return data

        inline = kwargs['rison'].get('inline')
        inline = inline if inline is not None else False

        api_token = kwargs['rison'].get('token')
        if api_token != os.getenv('ORDER_API_TOKEN'):
            return Response(
                response='Invalid API token',
                status=401,
                mimetype='application/json'
            )
        email = kwargs['rison'].get('email')
        snils = kwargs['rison'].get('snils')

        template_and_query = get_template_and_query()
        template = template_and_query['template']
        query = template_and_query['query']

        if email is None and snils is None:
            return Response(
                response='No email or SNILS provided',
                status=400,
                mimetype='application/json'
            )

        data = get_data_by_email_snils(email, snils)
        if data is None:
            return Response(
                response=json.dumps({'error': 'Not found', 'data': None, 'params': {'email': email,
                                                                                    'snils': snils}}),
                status=404,
                mimetype='application/json'
            )
        person = format_person_dict(dict(data))

        rendered = render_template_string(template, **person)
        pdf = pdfkit.from_string(rendered)
        response = make_response(pdf)

        order_date = person['original_order_date']
        day = order_date.day if order_date.day >= 10 else f'0{order_date.day}'
        month = order_date.month if order_date.month >= 10 else f'0{order_date.month}'
        file_name = f"Order-{person['order_number'][:-2]}st-{day}-{month}-{order_date.year}.pdf"
        response.headers['Content-Type'] = 'application/pdf'
        mode = 'inline' if inline else 'attachment'
        response.headers['Content-Disposition'] = f"{mode};filename*={file_name};filename={file_name}"
        return response
