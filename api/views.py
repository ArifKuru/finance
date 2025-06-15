import json
import os
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from google import genai
from google.genai import types
import time
# Varsayım: Bunlar ayrı bir yerde tanımlı
from .data_store import instructions, opponents
from elevenlabs.client import ElevenLabs
from elevenlabs import play
@require_GET
def gemini_debate_view(request):
    generate_and_save_audio("While a flurry of technical indicators might suggest an immediate Buy signal for it")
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

        audio_name = generate_and_save_audio(output_text)

        return JsonResponse({
            "response": output_text,
            "audio_name": audio_name
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


import os
from elevenlabs import ElevenLabs, play


def generate_and_save_audio(
        text: str,
        voice_id: str = "JBFqnCBsd6RMkjVDRZzb",
        model_id: str = "eleven_multilingual_v2",
        output_format: str = "mp3_44100_128",
        api_key: str = "sk_032dac68ede308a493fe1d2458692e7467b2508f3cc2b234",
        save_dir: str = None
) -> str:
    elevenlabs = ElevenLabs(api_key=api_key)

    # Audio verisi bir generator döner
    audio_gen = elevenlabs.text_to_speech.convert(
        text=text,
        voice_id=voice_id,
        model_id=model_id,
        output_format=output_format,
    )
    audio_bytes = b"".join(audio_gen)

    # Kayıt klasörü (varsayılan: ./media/audios)
    if save_dir is None:
        save_dir = os.path.join(os.getcwd(), "media", "audios")
    os.makedirs(save_dir, exist_ok=True)

    # Benzersiz dosya ismi
    timestamp = int(time.time())
    audio_name = f"audio_{timestamp}.mp3"
    save_path = os.path.join(save_dir, audio_name)

    # Kaydet
    with open(save_path, "wb") as f:
        f.write(audio_bytes)

    print(f"✅ Audio saved to: {save_path}")
    return audio_name
