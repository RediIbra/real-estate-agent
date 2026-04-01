# API Documentation

## Base URL
- Development: `http://localhost:8000`
- Production: `https://api.yourdomain.com`

## Authentication
All protected endpoints require a JWT token in the Authorization header:
```
Authorization: Bearer <token>
```

---

## Authentication Endpoints

### Register User
```
POST /auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "username": "username",
  "password": "password"
}

Response:
{
  "id": 1,
  "email": "user@example.com",
  "username": "username"
}
```

### Login
```
POST /auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password"
}

Response:
{
  "access_token": "jwt_token",
  "token_type": "bearer"
}
```

### Get Gmail Auth URL
```
GET /auth/gmail/auth-url

Response:
{
  "auth_url": "https://accounts.google.com/o/oauth2/v2/auth?..."
}
```

### Gmail OAuth Callback
```
GET /auth/gmail/callback?code=auth_code&state=state_value
```

### Get Current User
```
GET /auth/me
Authorization: Bearer <token>

Response:
{
  "id": 1,
  "email": "user@example.com",
  "username": "username",
  "full_name": "User Name",
  "gmail_connected": true,
  "smartsheet_connected": false
}
```

---

## Email Endpoints

### List Emails
```
GET /emails/
Authorization: Bearer <token>

Response:
{
  "emails": [
    {
      "id": 1,
      "gmail_id": "gmail_message_id",
      "sender": "client@example.com",
      "subject": "Property Inquiry",
      "body": "I'm interested in the listing at...",
      "received_at": "2024-03-04T10:30:00",
      "read": false
    }
  ]
}
```

### Get Single Email
```
GET /emails/{email_id}
Authorization: Bearer <token>

Response:
{
  "id": 1,
  "gmail_id": "gmail_message_id",
  "sender": "client@example.com",
  "recipient": "agent@example.com",
  "subject": "Property Inquiry",
  "body": "Email body content",
  "received_at": "2024-03-04T10:30:00",
  "read": false
}
```

### Sync Gmail Emails
```
POST /emails/sync
Authorization: Bearer <token>

Response:
{
  "synced_count": 5,
  "message": "Successfully synced 5 emails from Gmail"
}
```

### Mark Email as Read
```
POST /emails/{email_id}/mark-read
Authorization: Bearer <token>

Response:
{
  "id": 1,
  "read": true
}
```

### Send Email Reply
```
POST /emails/{email_id}/send-reply
Authorization: Bearer <token>
Content-Type: application/json

{
  "reply_content": "Thank you for your inquiry. I'd be happy to help..."
}

Response:
{
  "success": true,
  "message": "Reply sent successfully",
  "email_id": 1
}
```

---

## LLM Endpoints

### Generate AI Reply
```
POST /llm/generate-reply
Authorization: Bearer <token>
Content-Type: application/json

{
  "email_id": 1
}

Response:
{
  "email_id": 1,
  "generated_reply": "Thank you for reaching out. I appreciate your interest in our services...",
  "model": "mistral"
}
```

### Check LLM Status
```
GET /llm/status

Response:
{
  "status": "available",
  "model": "mistral",
  "api_url": "http://localhost:11434"
}
```

---

## Smartsheet Endpoints

### Get Contacts
```
GET /smartsheet/contacts
Authorization: Bearer <token>

Response:
{
  "contacts": [
    {
      "id": "sheet_001",
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "555-1234",
      "status": "Lead"
    }
  ]
}
```

### Sync Contact
```
POST /smartsheet/sync-contact
Authorization: Bearer <token>
Content-Type: application/json

{
  "email": "newclient@example.com"
}

Response:
{
  "success": true,
  "contact_id": "sheet_002"
}
```

### Update Workflow Status
```
POST /smartsheet/update-workflow
Authorization: Bearer <token>
Content-Type: application/json

{
  "email_id": 1,
  "status": "Replied"
}

Response:
{
  "success": true,
  "message": "Workflow updated in Smartsheet"
}
```

---

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message description"
}
```

Common HTTP Status Codes:
- 200: Success
- 201: Created
- 400: Bad Request
- 401: Unauthorized
- 403: Forbidden
- 404: Not Found
- 500: Internal Server Error
