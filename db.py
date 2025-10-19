from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, declarative_base, mapped_column, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = "User"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str]
    password: Mapped[str]

    flags: Mapped[list["Flag"]] = relationship(back_populates="user")


class Flag(Base):
    __tablename__ = "Flag"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    header: Mapped[str]
    content: Mapped[str]
    user_creator: Mapped[int] = mapped_column(ForeignKey("User.id", ondelete="CASCADE"))

    user: Mapped[User] = relationship(back_populates="flags")
