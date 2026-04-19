import streamlit as st
import preprocessor, helper
import matplotlib.pyplot as plt
import seaborn as sns

from imojify import imojify
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
import numpy as np

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="WhatsApp Chat Analyzer", layout="wide")

st.markdown(
    """
    <style>
    div[data-testid="stTextArea"] textarea {
        background-color: #0f172a0d;
        border-radius: 10px;
        border: 1px solid #4b5563;
        font-size: 1rem;
        line-height: 1.4;
        padding: 10px;
    }
    .stDataFrame { font-size: 0.9rem; }

    /* Q&A answer box */
    .qa-answer-box {
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
        border-left: 4px solid #0ea5e9;
        border-radius: 8px;
        padding: 16px 20px;
        margin-top: 10px;
        font-size: 1rem;
        line-height: 1.6;
        color: #0c4a6e;
    }
    .qa-meta {
        font-size: 0.78rem;
        color: #64748b;
        margin-top: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.title("💬 WhatsApp Chat Analyzer")

uploaded_file = st.sidebar.file_uploader("Choose a file")

if uploaded_file is not None:
    bytes_data = uploaded_file.getvalue()
    data = bytes_data.decode("utf-8")
    df = preprocessor.preprocess(data)

    # Fetch unique users
    user_list = df['user'].unique().tolist()
    if 'group_notification' in user_list:
        user_list.remove('group_notification')
    user_list.sort()
    user_list.insert(0, "Overall")

    selected_user = st.sidebar.selectbox("Show analysis for", user_list)

    # ── Show Analysis button ──────────────────────────────────────────────────
    if "show_analysis" not in st.session_state:
        st.session_state["show_analysis"] = False

    def enable_analysis():
        st.session_state["show_analysis"] = True

    st.sidebar.button("📊 Show Analysis", on_click=enable_analysis)

    # ── Sidebar Search ────────────────────────────────────────────────────────
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔍 Search Messages")
    search_query = st.sidebar.text_input("Enter keyword to search", key="sidebar_search")
    search_clicked = st.sidebar.button("Search")

    # ── MAIN CONTENT ──────────────────────────────────────────────────────────
    if st.session_state["show_analysis"]:

        # ── Search results (shown at top if triggered) ────────────────────────
        if search_clicked and search_query.strip() != "":
            st.title(f"🔍 Search Results — \"{search_query}\"")
            if selected_user != "Overall":
                st.caption(f"Filtered for user: **{selected_user}**")
            else:
                st.caption("Showing results from **all users**")

            result_df = helper.search_messages(df, search_query, selected_user)

            if result_df.empty:
                st.warning("No messages found matching your search.")
            else:
                st.success(f"Found **{len(result_df)}** message(s) — sorted newest first")

                result_df['Message'] = result_df['Message'].str.replace(
                    search_query, f"**{search_query}**", case=False, regex=False
                )

                st.dataframe(
                    result_df,
                    use_container_width=True,
                    height=500,
                    column_config={
                        "User":    st.column_config.TextColumn("👤 User",    width="medium"),
                        "Message": st.column_config.TextColumn("💬 Message", width="large"),
                        "Date":    st.column_config.TextColumn("📅 Date",    width="small"),
                        "Time":    st.column_config.TextColumn("🕐 Time",    width="small"),
                    }
                )

                csv = result_df.to_csv(index=False).encode('utf-8')
                st.download_button("⬇️ Download Results as CSV", csv,
                                   "chat_search_results.csv", "text/csv")

            st.markdown("---")

        # ── TOP STATISTICS ────────────────────────────────────────────────────
        num_messages, words, media_count, num_links = helper.fetch_stats(selected_user, df)
        st.title('📈 Top Statistics')
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.subheader("Total Messages")
            st.title(num_messages)
        with col2:
            st.subheader("Total Words")
            st.title(words)
        with col3:
            st.subheader("Media Files")
            st.title(media_count)
        with col4:
            st.subheader("Links Shared")
            st.title(num_links)

        # ── AI SUMMARY ────────────────────────────────────────────────────────
        st.markdown("---")
        if selected_user == "Overall":
            st.title("🤖 AI Summary — Overall Group")
            st.caption("Analyzes the entire group chat — tone, topics, roles of members, and key themes.")
        else:
            st.title(f"🤖 AI Summary — {selected_user}")
            st.caption(f"Analyzes only **{selected_user}'s** messages.")

        if st.button("✨ Generate AI Summary"):
            with st.spinner("Analyzing conversation with AI..."):
                summary_text = helper.summarize_chat_from_df(selected_user, df)
                st.info(summary_text)

        # ── AI Q&A ────────────────────────────────────────────────────────────
        st.markdown("---")

        if selected_user == "Overall":
            st.title("💬 Ask AI About This Chat")
            st.caption(
                "Ask any natural language question about the **full group chat**. "
                "Examples: *Who mentioned the internship?* · *When was the last exam discussed?* "
                "· *Who shared the most links?*"
            )
        else:
            st.title(f"💬 Ask AI About {selected_user}")
            st.caption(
                f"Ask questions about **{selected_user}'s** messages only. "
                f"Examples: *What topics does {selected_user} usually discuss?* "
                f"· *Did {selected_user} mention any deadlines?*"
            )

        # Example chips to inspire the user
        st.markdown("**Try asking:**")
        example_cols = st.columns(3)
        example_questions = [
            "Who mentioned the internship?",
            "When was the deadline discussed?",
            "Who shared the most links?",
        ]
        if selected_user != "Overall":
            example_questions = [
                f"What does {selected_user} talk about most?",
                f"Did {selected_user} mention any deadlines?",
                f"What links did {selected_user} share?",
            ]

        for col, eq in zip(example_cols, example_questions):
            with col:
                if st.button(f"_{eq}_", key=f"eq_{eq}"):
                    st.session_state["qa_question"] = eq

        # Q&A input
        qa_question = st.text_input(
            "Your question",
            value=st.session_state.get("qa_question", ""),
            placeholder="Type your question here...",
            key="qa_input",
            label_visibility="collapsed",
        )

        ask_clicked = st.button("🔎 Ask", type="primary", key="ask_btn")

        if ask_clicked and qa_question.strip():
            with st.spinner("Searching chat and thinking..."):
                result = helper.answer_question(qa_question, selected_user, df)

            answer    = result["answer"]
            ctx_count = result["context_count"]
            fallback  = result["used_fallback"]

            # Display answer in styled box
            st.markdown(
                f'<div class="qa-answer-box">{answer}</div>',
                unsafe_allow_html=True,
            )

            # Small metadata line
            if fallback:
                meta = f"ℹ️ No exact keyword matches — AI used the {ctx_count} most recent messages as context."
            else:
                meta = f"✅ AI analysed {ctx_count} relevant message(s) matching your question."

            st.markdown(f'<div class="qa-meta">{meta}</div>', unsafe_allow_html=True)

        elif ask_clicked:
            st.warning("Please type a question first.")

        st.markdown("---")

        # ── TIMELINE ──────────────────────────────────────────────────────────
        st.title('📅 Message Activity Over Time')

        st.subheader("Monthly Timeline")
        col1, col2 = st.columns([4, 1])
        with col1:
            timeline = helper.monthly_timeline(selected_user, df)
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.plot(timeline['time'], timeline['message'], marker='o', linestyle='-',
                    color='g', linewidth=2, markersize=6)
            plt.xticks(rotation=90)
            plt.grid(True, linestyle='--', alpha=0.6)
            plt.xlabel("Timeline", fontsize=12)
            plt.ylabel("Message Count", fontsize=12)
            st.pyplot(fig)

        st.subheader("Daily Timeline")
        col1, col2 = st.columns([0.9, 0.1])
        with col1:
            daily_timeline = helper.daily_timeline(selected_user, df)
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.plot(daily_timeline['only_date'], daily_timeline['message'], color='orange')
            plt.xticks(rotation=90)
            plt.grid(True, linestyle='--', alpha=0.6)
            plt.xlabel("Timeline", fontsize=12)
            plt.ylabel("Message Count", fontsize=12)
            st.pyplot(fig)

        # ── ACTIVITY MAP ──────────────────────────────────────────────────────
        st.title("🗺️ Activity Map")
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Most Busy Day")
            busy_day = helper.week_activity_map(selected_user, df)
            fig, ax = plt.subplots()
            ax.bar(busy_day.index, busy_day.values, color='skyblue', edgecolor='black')
            ax.set_xlabel("Day of the Week", fontsize=12)
            ax.set_ylabel("Message Count", fontsize=12)
            plt.xticks(rotation=45)
            plt.grid(axis='y', linestyle='--', alpha=0.6)
            st.pyplot(fig)

        with col2:
            st.subheader("Most Busy Month")
            busy_month = helper.month_activity_map(selected_user, df)
            fig, ax = plt.subplots()
            ax.bar(busy_month.index, busy_month.values, color='seagreen', edgecolor='black')
            ax.set_xlabel("Month", fontsize=12)
            ax.set_ylabel("Message Count", fontsize=12)
            plt.xticks(rotation=45)
            plt.grid(axis='y', linestyle='--', alpha=0.6)
            st.pyplot(fig)

        # ── MOST ACTIVE USERS (Overall only) ──────────────────────────────────
        if selected_user == 'Overall':
            st.title("👥 Most Active Users")
            x, new_df = helper.most_busy_users(df)
            fig, ax = plt.subplots()
            col1, col2 = st.columns(2)
            with col1:
                ax.bar(x.index, x.values)
                ax.set_title("Most Active Users", fontsize=14, fontweight="bold", color="darkblue")
                ax.set_xlabel("Users", fontsize=12)
                ax.set_ylabel("Number of Messages", fontsize=12)
                ax.grid(axis="x", linestyle="--", alpha=0.7)
                plt.xticks(rotation=45)
                st.pyplot(fig)
            with col2:
                new_df.index = new_df.index + 1
                st.dataframe(new_df, height=480)

        # ── WORD CLOUD + COMMON WORDS ─────────────────────────────────────────
        st.title("☁️ Most Common Words")
        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader("Word Cloud")
            df_wc = helper.create_wordcloud(selected_user, df)
            fig, ax = plt.subplots(figsize=(5, 5))
            ax.imshow(df_wc)
            ax.axis("off")
            st.pyplot(fig)

        with col2:
            st.subheader("Word Frequency")
            most_common_df = helper.most_common_words(selected_user, df)
            fig, ax = plt.subplots(figsize=(5, 5))
            ax.set_title("Most Used Words", fontsize=14, fontweight="bold", color="darkblue")
            ax.set_xlabel("Number of times used", fontsize=12)
            ax.set_ylabel("Words", fontsize=12)
            ax.barh(most_common_df[0], most_common_df[1])
            plt.xticks(rotation='vertical')
            st.pyplot(fig)

        # ── EMOJI ANALYSIS ────────────────────────────────────────────────────
        st.title("😊 Emoji Analysis")
        emoji_df = helper.emoji_helper(selected_user, df)

        col1, col2 = st.columns(2)

        with col1:
            st.dataframe(emoji_df, height=480)

        with col2:
            if not emoji_df.empty:
                fig, ax = plt.subplots(figsize=(3, 3))
                sizes  = emoji_df["Number of time used"].head()
                emojis = emoji_df["Emojis"].head()

                wedges, texts, autotexts = ax.pie(
                    sizes,
                    labels=[""] * len(emojis),
                    autopct="%0.2f%%",
                    startangle=90,
                    radius=0.8,
                    textprops={"fontsize": 7},
                )

                for i, (emoji_char, count) in enumerate(zip(emojis, sizes)):
                    try:
                        img_path = imojify.get_img_path(emoji_char)
                        if img_path:
                            img = plt.imread(img_path)
                            angle = wedges[i].theta1 + (wedges[i].theta2 - wedges[i].theta1) / 2
                            x = 0.85 * np.cos(np.radians(angle))
                            y = 0.85 * np.sin(np.radians(angle))
                            im = OffsetImage(img, zoom=0.025)
                            ab = AnnotationBbox(im, (x, y), frameon=False, pad=1)
                            ax.add_artist(ab)
                        else:
                            angle = wedges[i].theta1 + (wedges[i].theta2 - wedges[i].theta1) / 2
                            x = 0.9 * np.cos(np.radians(angle))
                            y = 0.9 * np.sin(np.radians(angle))
                            ax.text(x, y, emoji_char, ha="center", va="center", fontsize=14)
                    except Exception:
                        angle = wedges[i].theta1 + (wedges[i].theta2 - wedges[i].theta1) / 2
                        x = 0.9 * np.cos(np.radians(angle))
                        y = 0.9 * np.sin(np.radians(angle))
                        ax.text(x, y, emoji_char, ha="center", va="center", fontsize=14)

                ax.set_title("Most Used Emojis", fontsize=6, pad=10)
                ax.axis("equal")
                plt.tight_layout()
                st.pyplot(fig)
            else:
                st.write("No emojis found in the selected conversation.")