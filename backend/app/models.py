from sqlalchemy import Column, Integer, String, Date, Time, Boolean, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base

class Production(Base):
    __tablename__ = "productions"

    id        = Column(Integer, primary_key=True, autoincrement=True)
    title     = Column(String, nullable=False)
    category  = Column(String)
    venue     = Column(String)
    run_start = Column(Date)
    run_end   = Column(Date)
    synopsis  = Column(Text)

    shows = relationship("Show", back_populates="production")
    tags  = relationship("ProductionTag", back_populates="production")
    viewing_logs = relationship("ViewingLog", back_populates="production")


class Actor(Base):
    __tablename__ = "actors"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    name        = Column(String, nullable=False)
    profile_url = Column(String)

    castings = relationship("Casting", back_populates="actor")


class Show(Base):
    __tablename__ = "shows"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    production_id = Column(Integer, ForeignKey("productions.id"), nullable=False)
    show_date     = Column(Date, nullable=False)
    show_time     = Column(Time, nullable=False)
    is_cancelled  = Column(Boolean, default=False)
    notice        = Column(Text)

    production   = relationship("Production", back_populates="shows")
    castings     = relationship("Casting", back_populates="show")
    viewing_logs = relationship("ViewingLog", back_populates="show")


class Casting(Base):
    __tablename__ = "castings"
    __table_args__ = (
        UniqueConstraint("show_id", "role", name="uq_show_role"),
    )

    id       = Column(Integer, primary_key=True, autoincrement=True)
    show_id  = Column(Integer, ForeignKey("shows.id"), nullable=False)
    actor_id = Column(Integer, ForeignKey("actors.id"), nullable=False)
    role     = Column(String, nullable=False)

    show  = relationship("Show", back_populates="castings")
    actor = relationship("Actor", back_populates="castings")


class ViewingLog(Base):
    __tablename__ = "viewing_logs"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    show_id       = Column(Integer, ForeignKey("shows.id"), nullable=True)   # nullable로 변경
    production_id = Column(Integer, ForeignKey("productions.id"), nullable=True)  # 직접 참조 추가
    status        = Column(String, default="watched")  # planned / watched / reviewed
    rating        = Column(Integer)
    memo          = Column(Text)
    viewed_at     = Column(Date, nullable=False)

    show       = relationship("Show", back_populates="viewing_logs")
    production = relationship("Production")  # 추가


class ProductionTag(Base):
    __tablename__ = "production_tags"
    __table_args__ = (
        UniqueConstraint("production_id", "tag_category", "tag_value",
                         name="uq_production_tag"),
    )

    id            = Column(Integer, primary_key=True, autoincrement=True)
    production_id = Column(Integer, ForeignKey("productions.id"), nullable=False)
    tag_category  = Column(String, nullable=False)
    tag_value     = Column(String, nullable=False)
    source        = Column(String, default="llm")

    production = relationship("Production", back_populates="tags")