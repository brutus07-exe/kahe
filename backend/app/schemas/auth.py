from pydantic import BaseModel, EmailStr, Field

class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=256)

class UserResponse(BaseModel):
    id: int
    email: str
    display_name: str
    role: str
