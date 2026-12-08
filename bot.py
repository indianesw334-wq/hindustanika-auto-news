
import os
import json
import re
import base64
import random
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

def d(b64_str):
    return base64.b64decode(b64_str).decode("utf-8")

# Clean Thumbnail Hindi News Sources
CLEAN_HINDI_SOURCES = [
    (d("aHR0cHM6Ly93d3cuYW1hcnVqYWxhLmNvbS9pbmRpYS1uZXdz"), "Amar Ujala"),
    (d("aHR0cHM6Ly93d3cubGl2ZWhpbmR1c3Rhbi5jb20vbmF0aW9uYWwvbmV3cw=="), "Live Hindustan"),
    (d("aHR0cHM6Ly9uYXZiaGFyYXR0aW1lcy5pbmRpYXRpbWVzLmNvbS9pbmRpYS9hcnRpY2xlbGlzdC8xNTY0NDc1LmNtcw=="), "Navbharat Times"),
    (d("aHR0cHM6Ly93d3cucGF0cmlrYS5jb20vbmF0aW9uYWwtbmV3cy8="), "Rajasthan Patrika")
]

TOKEN_ENDPOINT = d("aHR0cHM6Ly9vYXV0aDIuZ29vZ2xlYXBpcy5jb20vdG9rZW4=")
BLOGGER_BASE = d("aHR0cHM6Ly93d3cuZ29vZ2xlYXBpcy5jb20vYmxvZ2dlci92My9ibG9ncy8=")

LANG_PATTERN = r'[\u0900-\u097F]'
HISTORY_FILE = "posted_urls.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "hi,en-US;q=0.9,en;q=0.8"
}

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except Exception:
                return []
    return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-500:], f, ensure_ascii=False, indent=2)

def get_access_token():
    data = {
        "client_id": os.environ["CLIENT_ID"].strip(),
        "client_secret": os.environ["CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token"
    }

    res = requests.post(TOKEN_ENDPOINT, data=data, timeout=20)

    if res.status_code != 200:
        print(f"TOKEN ERROR: {res.text}")

    res.raise_for_status()
    return res.json()["access_token"]

# Clean Thumbnail Filter
def is_clean_image(img_url):
    if not img_url or not img_url.startswith("http"):
        return False

    bad_patterns = [
        "logo",
        "watermark",
        "default",
        "placeholder",
        "banner",
        "breaking",
        "no-image",
        "thumb_default",
        "social-share"
    ]

    lower_url = img_url.lower()
    return not any(bad in lower_url for bad in bad_patterns)

# Automatic SEO and Category Labels
def detect_seo_labels(title, body):
    text = (title + " " + body).lower()
    labels = ["featured", "भारत"]

    keywords = {
        "राजनीति": ["मुख्यमंत्री", "प्रधानमंत्री", "मोदी", "राहुल", "योगी", "भाजपा", "कांग्रेस", "सपा", "चुनाव", "संसद", "राजनीति"],
        "क्राइम": ["पुलिस", "गिरफ्तार", "चोरी", "हत्या", "अपराध", "मुकदमा", "हादसा", "शव"],
        "शिक्षा": ["स्कूल", "कॉलेज", "छात्र", "परीक्षा", "शिक्षा", "भर्ती", "यूनिवर्सिटी", "रिजल्ट"],
        "स्वास्थ्य": ["अस्पताल", "डॉक्टर", "स्वास्थ्य", "बीमारी", "इलाज", "मेडिकल", "दवा"],
        "मनोरंजन": ["फिल्म", "अभिनेता", "अभिनेत्री", "सिनेमा", "बॉलीवुड", "सलमान", "शाहरुख"],
        "खेल": ["क्रिकेट", "मैच", "टीम इंडिया", "कोहली", "रोहित", "खेल", "आईपीएल"],
        "बिजनेस": ["सोना", "चांदी", "शेयर बाजार", "बैंक", "रुपया", "कारोबार", "टैक्स", "महंगाई"],
        "टेक्नोलॉजी": ["मोबाइल", "स्मार्टफोन", "एआई", "इंटरनेट", "ऐप", "लॉन्च", "टेक"],
        "उत्तरप्रदेश": ["उत्तर प्रदेश", "लखनऊ", "नोएडा", "वाराणसी", "कानपुर", "अयोध्या", "प्रयागराज"],
        "राजस्थान": ["राजस्थान", "जयपुर", "जोधपुर", "उदयपुर", "कोटा"],
        "बिहार": ["बिहार", "पटना", "गया", "मुजफ्फरपुर"],
        "मध्य प्रदेश": ["मध्य प्रदेश", "भोपाल", "इंदौर", "उज्जैन"]
    }

    for label, words in keywords.items():
        for w in words:
            if w in text:
                labels.append(label)
                break

    return list(dict.fromkeys(labels))[:6]

# Extract Hindi News Article Links
def get_article_links(section_url):
    links = []

    res = requests.get(
        section_url,
        headers=HEADERS,
        timeout=20
    )

    if res.status_code != 200:
        return links

    soup = BeautifulSoup(res.text, "html.parser")

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        txt = a.get_text(" ", strip=True)
        full_url = urljoin(section_url, href)

        if len(txt) > 22 and re.search(LANG_PATTERN, txt):
            if any(char.isdigit() for char in full_url) and full_url.startswith("http"):
                if not any(x in full_url.lower() for x in [
                    "/videos/",
                    "/web-stories/",
                    "/photos/",
                    "/live-tv/"
                ]):
                    if full_url not in links:
                        links.append(full_url)

    return links[:15]

# Extract Article and Clean Thumbnail
def extract_full_article(article_url):
    res = requests.get(
        article_url,
        headers=HEADERS,
        timeout=20
    )

    if res.status_code != 200:
        return "", "", []

    soup = BeautifulSoup(res.text, "html.parser")

    title = ""

    h1 = soup.find("h1")

    if h1:
        title = h1.get_text(" ", strip=True)

    if not title:
        og_title = soup.find("meta", property="og:title")

        if og_title and og_title.get("content"):
            title = og_title["content"].strip()

    image_url = ""

    og_img = soup.find("meta", property="og:image")

    if og_img and og_img.get("content"):
        img = og_img["content"].strip()

        if is_clean_image(img):
            image_url = img

    paragraphs = []

    junk_phrases = [
        "ये भी पढ़ें",
        "read also",
        "subscribe",
        "whatsapp",
        "telegram",
        "copyright",
        "all rights reserved",
        "follow us",
        "advertisement",
        "cookies",
        "download app",
        "विस्तार",
        "विज्ञापन हटाएं",
        "को पसंदीदा स्रोत बनाएं"
    ]

    for p in soup.find_all("p"):
        txt = p.get_text(" ", strip=True)

        if len(txt) > 55 and re.search(LANG_PATTERN, txt):
            if not any(j in txt.lower() for j in junk_phrases):
                if txt not in paragraphs:
                    paragraphs.append(txt)

    return title, image_url, paragraphs[:5]

# Publish News to Blogger
def publish_to_blogger(token, title, html_content, labels, meta_desc):
    blog_id = os.environ["BLOG_ID"].strip()

    api_url = f"{BLOGGER_BASE}{blog_id}/posts/"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    payload = {
        "kind": "blogger#post",
        "blog": {"id": blog_id},
        "title": title,
        "content": html_content,
        "labels": labels,
        "customMetaData": meta_desc[:150]
    }

    res = requests.post(
        api_url,
        headers=headers,
        json=payload,
        timeout=25
    )

    if res.status_code not in (200, 201):
        print(f"BLOGGER ERROR ({res.status_code}): {res.text}")

    res.raise_for_status()

    return res.json().get("url")

# Main Auto News System
def main():
    history = load_history()
    posted_something = False

    sources = list(CLEAN_HINDI_SOURCES)
    random.shuffle(sources)

    for section_url, source_name in sources:

        if posted_something:
            break

        print(f"Scanning: {source_name}")

        try:
            article_links = get_article_links(section_url)

            for link in article_links:

                if link in history:
                    continue

                title, image_url, paragraphs = extract_full_article(link)

                if not title or not re.search(LANG_PATTERN, title) or title in history:
                    continue

                if not image_url or len(paragraphs) < 2:
                    continue

                labels = detect_seo_labels(
                    title,
                    " ".join(paragraphs)
                )

                seo_keywords_line = ", ".join(labels)

                meta_description = f"{title} - {paragraphs[0][:110]}..."

                body_html = "".join([
                    f"<p style='font-size:16px; line-height:1.8; margin-bottom:15px;'>{p}</p>"
                    for p in paragraphs
                ])

                full_html = f"""
                <div style="text-align:center; margin-bottom:20px;">
                    <img src="{image_url}"
                         alt="{title}"
                         title="{title}"
                         style="max-width:100%; height:auto; border-radius:8px;" />

                    <p style="font-size:12px; color:#777; margin-top:5px;">
                        Image Source: {source_name}
                    </p>
                </div>

                {body_html}

                <div style="background:#f8f9fa; border-left:4px solid #ff0000; padding:12px 15px; margin-top:25px; font-size:14px; color:#444;">

                    <p style="margin:0 0 8px 0;">
                        <strong>मूल समाचार स्रोत (Original Source):</strong>
                        <a href="{link}" target="_blank" rel="nofollow noopener">
                            {source_name} पर पूरी रिपोर्ट पढ़ें
                        </a>
                    </p>

                    <p style="margin:0 0 8px 0; font-size:12px; color:#666;">
                        <strong>संबंधित विषय (Tags):</strong>
                        {seo_keywords_line}
                    </p>

                    <p style="margin:0; font-size:12px; color:#777;">
                        <em>
                            अस्वीकरण (Disclaimer): यह समाचार सार्वजनिक रूप से उपलब्ध मीडिया रिपोर्ट्स के सारांश पर आधारित है।
                            सभी कॉपीराइट और सर्वाधिकार मूल प्रकाशक ({source_name}) के पास सुरक्षित हैं।
                        </em>
                    </p>

                </div>
                """

                token = get_access_token()

                post_url = publish_to_blogger(
                    token,
                    title,
                    full_html,
                    labels,
                    meta_description
                )

                print(
                    f"SUCCESS! Published clean-thumbnail post from {source_name}: {post_url}"
                )

                history.append(link)
                history.append(title)

                save_history(history)

                posted_something = True

                break

        except Exception as e:
            print(f"Error ({source_name}): {e}")

    if not posted_something:
        print("No new valid article posted in this run.")

if __name__ == "__main__":
    main()
