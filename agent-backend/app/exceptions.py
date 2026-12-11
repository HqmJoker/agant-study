class UserNotFoundError(Exception):
    pass

class DuplicateUsernameError(Exception):
    pass

class DuplicateEmailError(Exception):
    pass

class UserCreateError(Exception):
    pass

class UserQueryError(Exception):
    pass

class UserUpdateError(Exception):
    pass

class LLMServiceError(Exception):
    pass

class LLMTimeoutError(LLMServiceError):
    pass

class LLMConnectionError(LLMServiceError):
    pass

class LLMProviderError(LLMServiceError):
    pass

class ConversationNotFoundError(Exception):
    pass

class JSONParseError(Exception):
    pass