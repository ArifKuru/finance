import bleach
from django import template
from bs4 import BeautifulSoup

register = template.Library()

@register.filter
def safe_truncate_html(value, word_limit=20):
    # HTML içeriği metne çevir
    soup = BeautifulSoup(value, 'html.parser')
    text = soup.get_text()

    # Kelimelere ayır ve sınırla
    words = text.split()
    if len(words) > word_limit:
        truncated = ' '.join(words[:word_limit]) + '...'
    else:
        truncated = text

    # Geriye sadece güvenli düz metin döndür
    return bleach.clean(truncated, tags=[], strip=True)
