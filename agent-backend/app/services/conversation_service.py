from sqlalchemy.orm import Session
from sqlalchemy import select
import uuid

from app.schemas.conversation import Message, Conversation
from app.models.conversation import ConversationTable, MessagesTable
from app.exceptions import ConversationNotFoundError
from datetime import datetime

class ConversationService:
    def get_conversation(self, db: Session, conversation_id: str) -> ConversationTable:
        conversation = db.execute(
            select(ConversationTable).where(ConversationTable.conversation_id == conversation_id)
        ).scalar_one_or_none()
        if not conversation:
            raise ConversationNotFoundError("会话不存在")
        return conversation
    def list_conversations(self, db: Session) -> list[Conversation]:
        query = select(ConversationTable).order_by(
            ConversationTable.updated_at.desc(),
            ConversationTable.id.desc(),
        )
        rows = list(db.execute(query).scalars().all())
        return [Conversation.model_validate(row) for row in rows]
    def create_conversation(self, db: Session, title: str) -> ConversationTable:
        conversation = ConversationTable(
            conversation_id = str(uuid.uuid4()),
            title = title
        )
        db.add(conversation)
        db.flush()
        return conversation
    def create_msg(self, db: Session, msg_obj: dict) -> Message:
        msg = MessagesTable(
            conversation_id = msg_obj["conversation_id"],
            role = msg_obj["role"],
            content = msg_obj["content"]
        )
        db.add(msg)
        db.flush()
        return msg
    def get_history_msg(self, db: Session, conversation_id: str) -> list[Message]:
        try:
            self.get_conversation(db, conversation_id)
            msg_query = (
                select(MessagesTable)
                .where(MessagesTable.conversation_id == conversation_id)
                .order_by(MessagesTable.created_at.asc(), MessagesTable.id.asc())
            )
            msgs = list(db.execute(msg_query).scalars().all())
            return [Message.model_validate(msg) for msg in msgs]
        except ConversationNotFoundError:
            raise
        except Exception:
            raise
    def save_msg(self, db: Session, conversation_id: str, msg_obj: list[dict]):
        try:
            if conversation_id:
                conversation = self.get_conversation(db, conversation_id)
                conversation.updated_at = datetime.now()
            else:
                title = self.gen_conversation_title(msg_obj)
                conversation_id = self.create_conversation(db, title).conversation_id

            for msg in msg_obj:
                msg["conversation_id"] = conversation_id
                msg = self.create_msg(db, msg)

            db.commit()
            return conversation_id
        except Exception:
            db.rollback()
            raise Exception("保存消息失败")
    
    def gen_conversation_title(self, msg_obj: list[dict]) -> str:
        first_user_content = next(
            (
                m.get("content", "").strip()
                for m in msg_obj
                if m.get("role") == "user" and m.get("content")
            ),
            "",
        )
        title = (
            first_user_content[:30] + "..."
            if len(first_user_content) > 30
            else (first_user_content or "新对话")
        )
        return title