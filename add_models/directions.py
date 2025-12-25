from flask_appbuilder import Model
from sqlalchemy import (
    Column,
    Integer,
    String
)


class DirectionList(Model):
    __tablename__ = "dir_list"

    dir_id = Column(Integer, primary_key=True)
    dir_title = Column(String, nullable=True)
    dir_abbr = Column(String, nullable=True)

    def __repr__(self) -> dict:
        return {'dir_id': self.dir_id,
                'dir_title': self.dir_title,
                'dir_abbr': self.dir_abbr}
