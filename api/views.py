import json
import os
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from google import genai
from google.genai import types

# Varsayım: Bunlar ayrı bir yerde tanımlı
from .data_store import instructions, opponents

@require_GET
def gemini_debate_view(request):
    try:
        instruction_id = int(request.GET.get("instruction_id"))
        opponent_id = int(request.GET.get("opponent_id"))
    except (TypeError, ValueError):
        return JsonResponse({"error": "instruction_id and opponent_id must be integers."}, status=400)

    data_raw = request.GET.get("data", "{}")
    prompt = request.GET.get("prompt", "")

    try:
        data = json.loads(data_raw)
    except json.JSONDecodeError:
        data = data_raw  # veya boş bırak

    if instruction_id not in instructions or opponent_id not in opponents:
        return JsonResponse({"error": "Invalid ID(s) provided."}, status=400)

    try:
        client = genai.Client(api_key="AIzaSyDb4V5xtHAY-vTp2UBl2xmUhfAFGQQiOR4")
        model = "gemini-2.5-flash-preview-04-17"

        contents = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=prompt)],
            ),
        ]

        tools = [types.Tool(google_search=types.GoogleSearch())]

        config = types.GenerateContentConfig(
            tools=tools,
            response_mime_type="text/plain",
            system_instruction=[
                types.Part.from_text(
                    text=f"""{instructions[instruction_id]}\n\nOpponent: {opponents[opponent_id]}\n\nData:\n{data}"""
                ),
            ]
        )

        output_text = ""
        for chunk in client.models.generate_content_stream(
            model=model,
            contents=contents,
            config=config,
        ):
            output_text += chunk.text

        return JsonResponse({"response": output_text})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

