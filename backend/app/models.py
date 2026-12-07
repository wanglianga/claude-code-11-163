"""数据模型：用户、消息键（含历史版本）、语境、译稿、审核结论、预填建议、事件日志、发布批次。"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(128))
    # 虚构平台，密码仅作演示，不做真实鉴权强度承诺。
    password: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(16))  # pm / translator / reviewer
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Page(Base):
    """虚构产品页面（文件页 / 促销页）。"""

    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    context_tag: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text, default="")


class MessageKey(Base):
    """消息键。键在项目内唯一；原文改字不换键，历史版本保留在 KeyRevision。"""

    __tablename__ = "message_keys"
    __table_args__ = (UniqueConstraint("key", name="uq_message_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(128), index=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id"))
    # 当前语境标签；键移到新语境后旧批次仍保留快照里的旧标签。
    context_tag: Mapped[str] = mapped_column(String(64), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    sample_data: Mapped[str] = mapped_column(Text, default="{}")  # JSON 字符串
    current_revision: Mapped[int] = mapped_column(Integer, default=1)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    page: Mapped[Page] = relationship()
    revisions: Mapped[list["KeyRevision"]] = relationship(
        back_populates="message_key", cascade="all, delete-orphan"
    )
    translations: Mapped[list["Translation"]] = relationship(
        back_populates="message_key", cascade="all, delete-orphan"
    )


class KeyRevision(Base):
    """原文版本快照。每次原文/语境变化新增一行，译稿与发布批次引用具体版本号。"""

    __tablename__ = "key_revisions"
    __table_args__ = (
        UniqueConstraint("key_id", "revision", name="uq_key_revision"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    key_id: Mapped[int] = mapped_column(ForeignKey("message_keys.id"), index=True)
    revision: Mapped[int] = mapped_column(Integer)
    source_template: Mapped[str] = mapped_column(Text)  # 规范 JSON
    context_tag: Mapped[str] = mapped_column(String(64))
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id"))
    change_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    message_key: Mapped[MessageKey] = relationship(back_populates="revisions")


class Translation(Base):
    """某键某目标语言的译稿与审核状态。

    状态机：empty -> draft -> submitted -> approved；退回回到 draft；
    源文版本变化时若曾批准则回到 submitted（重开审核），草稿保持 draft 并标记过期。
    """

    __tablename__ = "translations"
    __table_args__ = (
        UniqueConstraint("key_id", "language", name="uq_translation_key_language"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    key_id: Mapped[int] = mapped_column(ForeignKey("message_keys.id"), index=True)
    language: Mapped[str] = mapped_column(String(16), index=True)
    target_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="empty", index=True)
    source_revision: Mapped[int] = mapped_column(Integer, default=1)
    suggested: Mapped[bool] = mapped_column(Boolean, default=False)  # 当前译文是否来自预填建议
    last_translator: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_reviewer: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    message_key: Mapped[MessageKey] = relationship(back_populates="translations")


class ReviewRecord(Base):
    """审核结论流水：批准/退回都留痕，可追到具体原文版本与发布批次之外的历史。"""

    __tablename__ = "review_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    translation_id: Mapped[int] = mapped_column(ForeignKey("translations.id"), index=True)
    key_id: Mapped[int] = mapped_column(ForeignKey("message_keys.id"), index=True)
    language: Mapped[str] = mapped_column(String(16))
    action: Mapped[str] = mapped_column(String(16))  # approved / rejected
    source_revision: Mapped[int] = mapped_column(Integer)
    target_template: Mapped[str] = mapped_column(Text)
    reviewer: Mapped[str] = mapped_column(String(64))
    comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class PrefillSuggestion(Base):
    """预填建议记录（建议永不自动通过，只生成待审 draft）。"""

    __tablename__ = "prefill_suggestions"

    id: Mapped[int] = mapped_column(primary_key=True)
    target_key_id: Mapped[int] = mapped_column(ForeignKey("message_keys.id"), index=True)
    source_key_id: Mapped[int] = mapped_column(ForeignKey("message_keys.id"))
    language: Mapped[str] = mapped_column(String(16), index=True)
    strategy: Mapped[str] = mapped_column(String(32))  # cross_context / context_bound
    target_template: Mapped[str] = mapped_column(Text)
    applied: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class EventLog(Base):
    """平台操作审计日志。"""

    __tablename__ = "event_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(256), default="")
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


class ReleaseBatch(Base):
    """发布批次：按目标语言冻结快照，未审稿不得进包，缺译按固定规则回退原文并标识。"""

    __tablename__ = "release_batches"

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    language: Mapped[str] = mapped_column(String(16), index=True)
    status: Mapped[str] = mapped_column(String(16), default="published")  # published
    total_keys: Mapped[int] = mapped_column(Integer, default=0)
    translated_count: Mapped[int] = mapped_column(Integer, default=0)
    fallback_count: Mapped[int] = mapped_column(Integer, default=0)
    created_by: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    items: Mapped[list["ReleaseItem"]] = relationship(
        back_populates="batch", cascade="all, delete-orphan"
    )


class ReleaseItem(Base):
    """批次内逐键快照：当时原文、语境、译文、版本号、是否回退，保证新旧原文不混入同一批次。"""

    __tablename__ = "release_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("release_batches.id"), index=True)
    key_id: Mapped[int] = mapped_column(ForeignKey("message_keys.id"))
    key: Mapped[str] = mapped_column(String(128))
    page_code: Mapped[str] = mapped_column(String(64))
    context_tag: Mapped[str] = mapped_column(String(64))
    source_revision: Mapped[int] = mapped_column(Integer)
    source_template: Mapped[str] = mapped_column(Text)
    target_template: Mapped[str] = mapped_column(Text)
    is_fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewer: Mapped[str | None] = mapped_column(String(64), nullable=True)

    batch: Mapped[ReleaseBatch] = relationship(back_populates="items")
