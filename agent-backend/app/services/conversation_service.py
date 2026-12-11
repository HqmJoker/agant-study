from sqlalchemy.orm import Session
from sqlalchemy import select
import uuid

from app.schemas.conversation import Conversation, Message
from app.models.conversation import ConversationTable, MessagesTable
from app.exceptions import ConversationNotFoundError

class ConversationService:
    def get_conversation(self, db: Session, conversation_id: str) -> ConversationTable:
        conversation = db.execute(
            select(ConversationTable).where(ConversationTable.conversation_id == conversation_id)
        ).scalar_one_or_none()
        if not conversation:
            raise ConversationNotFoundError("会话不存在")
        return conversation
        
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
                self.get_conversation(db, conversation_id)

            with db.begin():

                if not conversation_id:
                    conversation_id = self.create_conversation(db, "新对话").conversation_id

                for msg in msg_obj:
                    msg["conversation_id"] = conversation_id
                    msg = self.create_msg(db, msg)
            return conversation_id
        except Exception:
            raise Exception("保存消息失败")
