from flask_appbuilder.api import protect, request
from flask import send_file
import io
from superset.views.base_api import BaseSupersetApi
from superset.custom_api.s3_core import S3Client

from flask_appbuilder.api import expose, rison

from dotenv import load_dotenv

import os


dotenv_path = os.path.join('superset', 'custom_api', '.env-api')
load_dotenv(dotenv_path)


class ReportsApi(BaseSupersetApi):
    resource_name = 'custom'
    include_route_methods = {"acn_report", "enrolled_order"}

    @rison()
    @expose('/acn_report', methods=('GET',))
    @protect(allow_browser_login=True)
    def acn_report(self, **kwargs):
        key_acn_report = kwargs['rison'].get('name_report')
        s3_client = S3Client(
            access_key=os.getenv('access_key'),
            secret_key=os.getenv('secret_key'),
            endpoint_url=os.getenv('endpoint_url'),
            bucket_name='admission-control-numbers-reports'
        )

        report_file = s3_client.get_file(key_acn_report)

        in_memory = io.BytesIO()
        in_memory.write(report_file)
        in_memory.seek(0)

        response = send_file(
            path_or_file=in_memory,
            mimetype='application/vnd.ms-excel',
            download_name=key_acn_report,
            as_attachment=True
        )

        if token := request.args.get("token"):
            response.set_cookie(token, "done", max_age=600)
        return response
