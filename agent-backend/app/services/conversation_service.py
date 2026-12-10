from sqlalchemy.orm import Session
from sqlalchemy import select
import uuid

from app.schemas.conversation import Conversation, Message
from app.models.conversation import ConversationTable, MessagesTable

class ConversationService:
    def create_conversation(self, db: Session, title: str) -> Conversation:
        conversation = ConversationTable(
            conversation_id = str(uuid.uuid4()),
            title = title
        )
        db.add(conversation)
        db.flush()
        return conversation

    def create_msg(self, db: Session, msgObj: dict) -> Message:
        msg = MessagesTable(
            conversation_id = msgObj["conversation_id"],
            role = msgObj["role"],
            content = msgObj["content"]
        )
        db.add(msg)
        db.flush()
        return msg
    def get_history_msg(self, db: Session, conversation_id: str) -> list[Message]:
        try:
            msg_query = (
                select(MessagesTable)
                .where(MessagesTable.conversation_id == conversation_id)
                .order_by(MessagesTable.created_at.asc())
            )
            msgs = list(db.execute(msg_query).scalars().all())
            return [Message.model_validate(msg) for msg in msgs]
        except Exception as e:
            raise e
