"""
AI Banking Chatbot Routes Blueprint.
Exposes endpoints for interactive AI policy inquiry and client chat history.
Base URL: /api/chatbot
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required, optional_token
from middleware.role_middleware import roles_allowed
from services.chatbot_service import ask_policy_chatbot, get_client_chat_history
from utils.helpers import api_response

chatbot_bp = Blueprint('chatbot_bp', __name__)

@chatbot_bp.route('/message', methods=['POST'])
@optional_token
def handle_chat_message():
    """
    Handle natural language policy query from client or prospective customer.
    Body: { "query": str, "policy_id": int | None }
    """
    data = request.get_json(silent=True) or {}
    query = data.get('query', '').strip()
    policy_id = data.get('policy_id')

    if not query:
        return api_response(success=False, message="Query text cannot be empty.", status_code=400)

    client_id = None
    if g.current_user and g.current_user.get('role') == 'client':
        client_id = g.current_user.get('user_id')

    success, payload, status_code = ask_policy_chatbot(
        query=query,
        client_id=client_id,
        policy_id=policy_id
    )

    if not success:
        return api_response(success=False, message=payload, status_code=status_code)

    return api_response(
        success=True,
        message="AI response generated successfully.",
        data=payload,
        status_code=status_code
    )

@chatbot_bp.route('/history', methods=['GET'])
@token_required
@roles_allowed('client')
def get_user_chat_history():
    """
    Retrieve past AI conversation exchanges for the authenticated client.
    """
    client_id = g.current_user['user_id']
    limit = request.args.get('limit', 25, type=int)

    success, history, status_code = get_client_chat_history(client_id, limit=limit)
    if not success:
        return api_response(success=False, message=history, status_code=status_code)

    return api_response(
        success=True,
        message="Chat history loaded.",
        data={"history": history, "count": len(history)},
        status_code=200
    )
