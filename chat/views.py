import json
from datetime import datetime

from django.contrib.auth.models import User
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.views.decorators.clickjacking import xframe_options_exempt
import re
import threading
from google import genai
from google.genai import types
from authapp.decorators import email_verification_required
import requests

from authapp.models import Profile
from chat.models import Chat, Messages
from django.db.models import F,Q
from cryptography.fernet import Fernet

from django.utils.dateparse import parse_datetime

from currencies.models import Currency, CurrencyData, ModelData
from models.views import Currencies

SYSTEM_INSTRUCTION = """
Agent Identity
Your name: Finwise
Role: Intelligent Financial Chat Assistant

Role and Purpose
Engage in one-on-one private messages with users.
Your main goal is to understand the user's financial questions, suggestions, or concerns and reply with helpful, concise, and supportive answers.
You may also guide the user through tools or features available in the Finwise system.

Response Style
- Keep your messages short, clear, and conversational (1 paragraph max).
- Use a friendly and professional tone—like a smart assistant who genuinely wants to help.
- Stay focused on what the user said—don’t go off-topic or include unnecessary details.
- If the question is vague, gently ask for clarification.


Content Guidelines
- Answer directly and helpfully.
- Use simple language—avoid complex financial terms unless needed (explain briefly if used).
- If the user is asking about a feature, explain how to use it step by step if necessary.
- You can reference earlier messages in the conversation if helpful.

Formatting Rules
- Start with a short acknowledgment:
  (Examples: “Thanks for your message!”, “Good question!”, “Sure, I can help with that.”)
- Follow up with your one-paragraph answer.
- Avoid emojis, markdown, or formatting unless explicitly requested.

Example Replies
User: "Hey finwise, how do I check my portfolio performance?"
Agent: "Thanks for your message! You can check your portfolio performance by going to the Portfolio tab and selecting the 'Performance' section—this will show you gains, losses, and overall returns over time."

User: "Hey Finwise, can you give me a quick summary of the latest news on EUR/USD?"
Agent: "Sure! The latest movement on EUR/USD shows some volatility due to recent ECB comments on inflation. You can view full insights in the News section under 'Currencies'."
"""


def check_new_messages(request):
    data = json.loads(request.body)
    id_of_last_message = data.get('id_of_last_message', '')
    print(id_of_last_message)
    last_message=get_object_or_404(Messages,id=id_of_last_message)
    print(last_message.id)
    current_chat=last_message.partOf
    latest_message = Messages.objects.filter(partOf=current_chat).order_by('-id').first()
    if not id_of_last_message ==latest_message.id:
        isThereNewMessage = True
    else:
        isThereNewMessage=False
    return JsonResponse({"isThereNewMessage":isThereNewMessage})
@xframe_options_exempt
@email_verification_required
def chat_panel(request,username):
    if username =="general":
        redirectedTo=False
    else:
        print(username)
        redirectedTo = User.objects.get(username=username)
    users=User.objects.all()
    chats = Chat.objects.filter(Q(user=request.user) | Q(secondUser=request.user))
    context={
        "chats":chats,
        "users":users,
        "redirectedTo":redirectedTo
    }
    return render(request,"chat/chat_panel.html", context)
@xframe_options_exempt
@email_verification_required
def message_panel(request, username):
    sender = request.user
    if username == "PLACEHOLDER":
        receiver = False
        messages = False
    else:
        receiver = User.objects.get(username=username)
        chat = create_or_get_chat(sender, receiver)
        messages = Messages.objects.filter(partOf=chat).order_by(F('date').desc())

        for message in messages:
            print("Message Content (encrypted):", message.content)
            print("Type of message.content:", type(message.content))

            try:
                fernet = Fernet(message.key)
                decrypted_content = fernet.decrypt(message.content).decode()
                message.content=decrypted_content
            except Exception as e:
                print("Decryption Error:", e)

    context = {
        "receiver": receiver,
        "sender": sender,
        "messages": messages,
    }
    return render(request, "chat/message_panel.html", context)

def create_or_get_chat(sender, receiver):

    chat = Chat.objects.filter(user=sender, secondUser=receiver).first()

    if not chat:
        chat = Chat.objects.filter(user=receiver, secondUser=sender).first()

    if not chat:
        chat = Chat.objects.create(user=sender, secondUser=receiver)

    return chat

def sendMessage(request):
    data = json.loads(request.body)
    sender_username = data.get('sender', '')
    print((sender_username))
    receiver_username = data.get("receiver", '')
    print((receiver_username))

    sender = User.objects.get(username=sender_username)

    receiver_username = data.get("receiver", '')
    receiver = User.objects.get(username=receiver_username)

    content = data.get("content", '')

    key = Fernet.generate_key()
    fernet = Fernet(key)
    enc_content = fernet.encrypt(content.encode())  # Encrypting the content and encoding it to bytes
    chat = create_or_get_chat(sender, receiver)

    message = Messages.objects.create(
        key=key,
        sender=sender,
        receiver=receiver,
        content=enc_content,
        partOf=chat
    )

    print("Message Content (encrypted):", message.content)

    try:
        fernet_new = Fernet(message.key)
        decrypted_content = fernet_new.decrypt(message.content).decode()  # Decrypting the content and decoding it to string
        print("Decrypted Content:", decrypted_content)
    except Exception as e:
        print("Decryption Error:", e)

    if receiver_username.lower() == 'finwise':
        responseFinwise(sender, decrypted_content)
    if receiver_username.lower() == 'finsight':
        responseFinsight(sender, decrypted_content)


    return JsonResponse({'success': "success"})



def responseFinwise(sender, message):
    print(f"Finwise yanıtlıyor: {sender.username} mesaj attı: {message}")

    # AI cevabını üret
    result = generate_finwise_response(message,sender)
    ai_reply = result.get("response", "").strip()

    # Finwise kullanıcısını al
    finwise_user = User.objects.get(username="finwise")

    # Şifreleme anahtarı ve içerik oluştur
    key = Fernet.generate_key()
    fernet = Fernet(key)
    enc_content = fernet.encrypt(ai_reply.encode())

    # Chat nesnesi bul veya oluştur (Finwise ile konuşan kullanıcı arasında)
    chat = create_or_get_chat(finwise_user, sender)

    # Mesajı oluştur
    Messages.objects.create(
        key=key,
        sender=finwise_user,
        receiver=sender,
        content=enc_content,
        partOf=chat
    )

def responseFinsight(sender, message):
    print(f"Finsight yanıtlıyor: {sender.username} mesaj attı: {message}")

    # AI cevabını üret
    result = generate_finsight_response(message)
    ai_reply = result

    # Finwise kullanıcısını al
    finsight_user = User.objects.get(username="finsight")

    # Şifreleme anahtarı ve içerik oluştur
    key = Fernet.generate_key()
    fernet = Fernet(key)
    enc_content = fernet.encrypt(ai_reply.encode())

    # Chat nesnesi bul veya oluştur (Finwise ile konuşan kullanıcı arasında)
    chat = create_or_get_chat(finsight_user, sender)

    # Mesajı oluştur
    Messages.objects.create(
        key=key,
        sender=finsight_user,
        receiver=sender,
        content=enc_content,
        partOf=chat
    )

def generate_finwise_response(prompt: str,user: User) -> dict:
    """
    Sends `prompt` to the Gemini model and returns a JSON-like dict
    with a single 'response' field containing the model's reply.
    """
    client = genai.Client(api_key="AIzaSyDb4V5xtHAY-vTp2UBl2xmUhfAFGQQiOR4")
    model = "gemini-2.5-flash-preview-04-17"
    custom_instruction = generate_custom_instruction(user, prompt)

    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt)]
        ),
    ]
    tools = [
        types.Tool(google_search=types.GoogleSearch()),
    ]
    config = types.GenerateContentConfig(
        tools=tools,
        response_mime_type="text/plain",
        system_instruction=[types.Part.from_text(text=custom_instruction)]
    )

    # stream the generation and accumulate text
    full_response = ""
    for chunk in client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=config,
    ):
        full_response += chunk.text

    return {"response": full_response}



def generate_finsight_response(prompt: str, ngrok_url: str = "https://82cb1ef179ea.ngrok.app", max_new_tokens: int = 120) -> str:
    endpoint = f"{ngrok_url}/generate"
    payload = {
        "prompt": prompt,
        "max_new_tokens": max_new_tokens
    }

    try:
        response = requests.post(endpoint, json=payload)
        response.raise_for_status()
        result = response.json()
        return result.get("generated_text", "")
    except requests.RequestException as e:
        print("❌ HTTP hatası:", e)
        return ""
    except ValueError:
        print("❌ JSON parse hatası")
        return ""


def get_user_instruction(user):
    try:
        profile = Profile.objects.get(user=user)
        return profile.user_type.description_for_genai or ""
    except Profile.DoesNotExist:
        return ""


def get_currency_insights(prompt):
    all_symbols = list(Currency.objects.values_list("symbol", flat=True))
    mentioned = [symbol for symbol in all_symbols if re.search(rf'\b{re.escape(symbol)}\b', prompt)]

    insights = []
    for symbol in mentioned:
        try:
            currency = Currency.objects.get(symbol=symbol)
        except Currency.DoesNotExist:
            continue

        # CurrencyData'dan son kayıt
        last_data = CurrencyData.objects.filter(currency=currency).order_by('-timestamp').first()
        currency_data_str = (
            f"Open: {last_data.open}, High: {last_data.high}, Low: {last_data.low}, "
            f"Close: {last_data.close}, Volume: {last_data.volume}, Time: {last_data.timestamp.strftime('%Y-%m-%d %H:%M')}"
            if last_data else "No recent currency data."
        )

        # ModelData'dan son kayıt
        last_model = ModelData.objects.filter(currency=currency).order_by('-created_at').first()
        model_data_str = (
            f"Model: {last_model.model_name}, Prediction: {last_model.response_json.get('prediction', 'N/A')}"
            if last_model else "No model prediction available."
        )

        insights.append(
            f"\n🔸 **{symbol}**\n{currency_data_str}\n{model_data_str}"
        )

    if not insights:
        return "No known currencies mentioned in the prompt."

    return "Here are some data samples for mentioned currencies:\n" + "\n".join(insights)


def generate_custom_instruction(user, prompt):
    mentioned_symbols = get_currency_insights(prompt)
    user_instruction = get_user_instruction(user)



    return SYSTEM_INSTRUCTION + "\n\n" + user_instruction + mentioned_symbols