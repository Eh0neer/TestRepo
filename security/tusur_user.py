import redis
import json

import requests

from superset import db
from superset.add_models_tusur.directions import DirectionList

REDIS_HOST = 'redis.tusur.ru'
REDIS_PORT = 6379
DIRECTORY_URL = 'https://directory.tusur.ru/api/persons/'


class TusurUser:
    profile_id: int | None = None
    directory_id: int | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None

    def __init__(self, session_id):

        self.sub_divisions: list = []
        self.roles: list = []

        r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=4)

        result = r.get(f'session:{session_id}')
        if result is not None:
            result = json.loads(result.decode('utf8').replace("'", '"'))
            user_id = result.get('warden.user.user.key')

            if user_id is not None:
                user_id = user_id[0][0]

                r.select(3)

                user_data = r.hgetall(f'user:{user_id}')
                d_user_data = dict()

                for key in user_data.keys():
                    new_key = key.decode('utf8')
                    d_user_data[new_key] = user_data[key].decode('utf8')

                self.profile_id = user_id
                self.directory_id = d_user_data.get('directory_id')
                self.first_name = d_user_data['name']
                self.last_name = d_user_data['surname']
                self.email = d_user_data['email']

            if self.directory_id is not None:
                data: dict = requests.get(DIRECTORY_URL + str(self.directory_id)).json()
                main_post = data.get('main_post')
                other_posts = data.get('other_posts')

                if main_post:

                    sub_division_id = main_post.get('subdivision').get('id')
                    dir_abbr = self._get_dir_abbr(sub_division_id)

                    if dir_abbr is not None:
                        sub_division = dir_abbr
                    else:
                        dir_abbr = main_post.get('subdivision').get('abbr')
                        sub_division = dir_abbr if dir_abbr is not None else main_post.get('subdivision').get('title')[:20]
                        self._add_dir(main_post)

                    self.sub_divisions.append(sub_division)

                if other_posts:
                    for post in other_posts:
                        sub_division_id = post.get('subdivision').get('id')
                        dir_abbr = self._get_dir_abbr(sub_division_id)

                        if dir_abbr is not None:
                            sub_division = dir_abbr
                        else:
                            dir_abbr = post.get('subdivision').get('abbr')
                            sub_division = dir_abbr if dir_abbr is not None else post.get('subdivision').get('title')[:20]
                            self._add_dir(post)

                        self.sub_divisions.append(sub_division)

                self.roles = list(map(lambda division: f'{division} (авт.)', self.sub_divisions))

    def _get_dir_abbr(self, dir_id: int) -> str | None:

        direction = db.session.query(DirectionList).filter(DirectionList.dir_id == dir_id).first()
        if direction is not None:
            return str(direction.dir_abbr) if direction.dir_abbr is not None else str(direction.dir_title)[:20]
        else:
            return None

    def _add_dir(self, post):

        dir_id = post.get('subdivision').get('id')
        title = post.get('subdivision').get('title')
        abbr = post.get('subdivision').get('abbr')

        new_direction = DirectionList(dir_id=dir_id, dir_title=title, dir_abbr=abbr)
        db.session.add(new_direction)

