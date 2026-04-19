from urlextract import URLExtract
from wordcloud import WordCloud
from collections import Counter
import pandas as pd
import emoji
import os
import re
import streamlit as st
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv(override=True)

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

extract = URLExtract()

def fetch_stats(selected_user, df):
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]

    num_messages = df.shape[0]
    words = []
    for message in df['message']:
        words.extend(message.split())

    media_count = df[df['message'] == '<Media omitted>\n'].shape[0]

    links = []
    for message in df['message']:
        links.extend(extract.find_urls(message))

    return num_messages, len(words), media_count, len(links)


def most_busy_users(df):
    temp = df[df['user'] != 'group_notification']
    temp = temp[~temp['message'].isin(["<Media omitted>\n", "This message was deleted\n"])]
    x = temp['user'].value_counts().head()
    df = temp['user'].value_counts(normalize=True).mul(100).round(2).reset_index()
    df.columns = ['name', 'percentage%']
    return x, df


def create_wordcloud(selected_user, df):
    f = open('stop_hinglish.txt', 'r')
    stop_words = f.read()

    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]

    temp = df[df['user'] != 'group_notification']
    temp = temp[~temp['message'].isin(["<Media omitted>\n", "This message was deleted\n"])]

    def remove_stop_words(message):
        y = []
        for word in message.lower().split():
            if word not in stop_words:
                y.append(word)
        return " ".join(y)

    wc = WordCloud(width=500, height=500, min_font_size=10, background_color='white')
    temp['message'] = temp['message'].apply(remove_stop_words)
    df_wc = wc.generate(temp['message'].str.cat(sep=" "))
    return df_wc


def most_common_words(selected_user, df):
    f = open('stop_hinglish.txt', 'r')
    stop_words = f.read()

    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]

    temp = df[df['user'] != 'group_notification']
    temp = temp[~temp['message'].isin(["<Media omitted>\n", "This message was deleted\n"])]

    words = []
    for message in temp['message']:
        for word in message.lower().split():
            if word not in stop_words:
                words.append(word)

    most_common_df = pd.DataFrame(Counter(words).most_common(20))
    return most_common_df


def emoji_helper(selected_user, df):
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]

    emojis = []
    for message in df['message']:
        emojis.extend([c for c in message if c in emoji.EMOJI_DATA])

    emoji_df = pd.DataFrame(Counter(emojis).most_common(len(Counter(emojis))))

    if emoji_df.empty:
        return pd.DataFrame(columns=["Emojis", "Number of time used"])

    emoji_df.columns = ["Emojis", "Number of time used"]
    emoji_df.index = emoji_df.index + 1
    return emoji_df


def monthly_timeline(selected_user, df):
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]

    timeline = df.groupby(['year', 'month_num', "month"]).count()['message'].reset_index()
    time = []
    for i in range(timeline.shape[0]):
        time.append(timeline['month'][i] + '-' + str(timeline['year'][i]))
    timeline['time'] = time
    return timeline


def daily_timeline(selected_user, df):
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]
    dailyy_timeline = df.groupby('only_date').count()['message'].reset_index()
    return dailyy_timeline


def week_activity_map(selected_user, df):
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]
    return df['day_name'].value_counts()


def month_activity_map(selected_user, df):
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]
    return df['month'].value_counts()


def activity_heatmap(selected_user, df):
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]
    user_heatmap = df.pivot_table(index='day_name', columns='period', values='message', aggfunc='count').fillna(0)
    return user_heatmap


# ─────────────────────────────────────────────────────────────────────────────
# AI SUMMARY
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def summarize_chat_from_df(selected_user, df):
    if selected_user != "Overall":
        df_to_use = df[df["user"] == selected_user]
    else:
        df_to_use = df

    if df_to_use.empty:
        return "No messages available to summarize."

    messages = df_to_use["message"].astype(str).tolist()
    MAX_MSG = 800
    chat_text = "\n".join(messages[-MAX_MSG:])

    prompt = (
        "You are a helpful assistant analyzing a WhatsApp chat export.\n"
        "Summarize this chat in ONE short paragraph of 50 words.\n"
        "- Identify if it's a group or personal chat.\n"
        "- Mention main topics and the overall mood.\n"
        "Do not list individual messages.\n\n"
        "Chat messages:\n"
        f"{chat_text}"
    )

    try:
        model = genai.GenerativeModel("models/gemini-2.5-flash")
        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        print(f"\n❌ DEBUG ERROR: {e}\n")
        if "429" in str(e):
            return "⚠️ AI Usage Limit Reached. Please wait a minute."
        return f"Error: {e}"


# ─────────────────────────────────────────────────────────────────────────────
# SEARCH MESSAGES
# ─────────────────────────────────────────────────────────────────────────────
def search_messages(df, keyword, selected_user="Overall"):
    if selected_user != "Overall":
        df = df[df['user'] == selected_user]

    df = df[df['user'] != 'group_notification']

    if keyword.strip() == "":
        return pd.DataFrame()

    filtered_df = df[df['message'].str.contains(keyword, case=False, na=False)]

    if filtered_df.empty:
        return pd.DataFrame()

    result = filtered_df[['user', 'message', 'date']].copy()
    result = result.sort_values(by='date', ascending=False)

    result['Date'] = result['date'].dt.strftime('%d %b %Y')
    result['Time'] = result['date'].dt.strftime('%I:%M %p')
    result['Year'] = result['date'].dt.year
    result['Message'] = result['message'].str.strip()

    result = result[['user', 'Message', 'Date', 'Time']].copy()
    result.columns = ['User', 'Message', 'Date', 'Time']

    return result.reset_index(drop=True)


# ─────────────────────────────────────────────────────────────────────────────
# AI Q&A — helper internals
# ─────────────────────────────────────────────────────────────────────────────

# Words to skip when pulling keywords from the user's question
_QUESTION_STOPWORDS = {
    "who", "what", "when", "where", "which", "how", "why", "did", "does",
    "do", "is", "are", "was", "were", "has", "have", "had", "the", "a",
    "an", "in", "on", "at", "to", "of", "about", "me", "tell", "find",
    "show", "give", "list", "any", "last", "first", "most", "least",
    "many", "much", "some", "all", "this", "that", "mentioned", "shared",
    "sent", "said", "talked", "discussed", "wrote", "asked", "can", "could",
    "would", "please", "hey", "okay", "ok",
}


def _extract_keywords(question: str) -> list:
    """Extract meaningful search keywords from the question — no API needed."""
    words = re.findall(r"[a-zA-Z]+", question.lower())
    return list(set(w for w in words if w not in _QUESTION_STOPWORDS and len(w) > 2))


def _build_context(selected_user: str, df: pd.DataFrame,
                   keywords: list, max_matches: int = 35,
                   fallback_recent: int = 20) -> tuple:
    """
    Pre-filter relevant messages using keywords extracted locally.
    Hard cap: never sends more than max_matches lines to Gemini.
    Returns (context_string, count, used_fallback).
    """
    base = df[df['user'] != 'group_notification'].copy()
    base = base[~base['message'].isin(["<Media omitted>\n", "This message was deleted\n"])]

    if selected_user != "Overall":
        base = base[base['user'] == selected_user]

    if base.empty:
        return "", 0, False

    used_fallback = False

    # Keyword-based filtering
    if keywords:
        pattern = "|".join(re.escape(k) for k in keywords)
        matched = base[base['message'].str.contains(pattern, case=False, na=False)]
    else:
        matched = pd.DataFrame()

    if len(matched) >= 3:
        # ✅ Keyword matches found — use them, strictly capped
        sample = matched.tail(max_matches)
    else:
        # ⚠️ Fallback: use recent messages only, strictly capped
        sample = base.tail(fallback_recent)
        used_fallback = True

    # Format each line compactly
    lines = sample.apply(
        lambda r: (
            f"[{r['date'].strftime('%d %b %Y, %I:%M %p')}] "
            f"{r['user']}: {r['message'].strip()}"
        ),
        axis=1
    ).tolist()

    return "\n".join(lines), len(lines), used_fallback


# ─────────────────────────────────────────────────────────────────────────────
# AI Q&A — main public function
# ─────────────────────────────────────────────────────────────────────────────
def answer_question(question: str, selected_user: str, df: pd.DataFrame) -> dict:
    """
    Answer a natural language question about the WhatsApp chat.

    Returns a dict:
        {
            "answer": str,          # AI answer text
            "context_count": int,   # how many messages were used as context
            "used_fallback": bool,  # True if no keyword matches → used recents
        }

    Token strategy:
      • Keywords extracted locally  → 0 API tokens
      • Only ~25-40 filtered messages sent → ~500-800 input tokens max
      • Output capped at 200 tokens
    """
    if not question.strip():
        return {"answer": "Please enter a question.", "context_count": 0, "used_fallback": False}

    keywords = _extract_keywords(question)

    # _build_context now returns (text, count, used_fallback) — all in one call
    context, context_count, used_fallback = _build_context(selected_user, df, keywords)

    if not context:
        return {
            "answer": "No messages available to search through.",
            "context_count": 0,
            "used_fallback": False,
        }

    # Scope note changes based on Overall vs specific user
    if selected_user == "Overall":
        scope_note = "You are analyzing the FULL group chat (all members)."
    else:
        scope_note = f"You are analyzing messages ONLY from the user: '{selected_user}'."

    prompt = (
        f"You are an assistant answering questions about a WhatsApp chat export.\n"
        f"{scope_note}\n\n"
        f"Question: {question}\n\n"
        f"Rules:\n"
        f"- Answer ONLY using the messages provided below.\n"
        f"- If the answer is not in the messages, say exactly: 'Not found in this chat.'\n"
        f"- If a date/time is relevant to the answer, mention it.\n"
        f"- If a specific person is relevant, name them.\n"
        f"- Be concise: 2 to 4 sentences max.\n\n"
        f"--- Chat Messages ---\n"
        f"{context}\n"
        f"--- End of Messages ---"
    )

    try:
        model = genai.GenerativeModel("models/gemini-2.5-flash")
        response = model.generate_content(
            prompt,
            generation_config={"max_output_tokens": 600}
        )
        return {
            "answer": response.text.strip(),
            "context_count": context_count,
            "used_fallback": used_fallback,
        }

    except Exception as e:
        print(f"\n❌ Q&A ERROR: {e}\n")
        if "429" in str(e):
            return {
                "answer": "⚠️ Rate limit hit. Wait 1–2 minutes and try again.",
                "context_count": 0,
                "used_fallback": False,
            }
        return {
            "answer": f"Error: {e}",
            "context_count": 0,
            "used_fallback": False,
        }