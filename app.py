import streamlit as st
import json
import os
from datetime import datetime, date, timedelta

WATER_GOAL = 3.0
CALORIE_LIMIT = 1700
CHALLENGE_DAYS = 30
DATA_FILE = os.path.join(os.path.dirname(__file__), "data.json")


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"users": [], "start_date": None, "logs": {}}


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def get_current_day(start_date_str):
    start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    delta = (date.today() - start).days + 1
    return max(1, min(delta, CHALLENGE_DAYS))


def date_for_day(start_date_str, day_num):
    start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    return start + timedelta(days=day_num - 1)


def user_stats(user_logs):
    days = len(user_logs)
    water_met = sum(1 for d in user_logs.values() if d.get("water", 0) >= WATER_GOAL)
    cal_met = sum(
        1
        for d in user_logs.values()
        if 0 < d.get("total_calories", 0) <= CALORIE_LIMIT
    )
    perfect = sum(
        1
        for d in user_logs.values()
        if d.get("water", 0) >= WATER_GOAL
        and 0 < d.get("total_calories", 0) <= CALORIE_LIMIT
    )
    avg_water = (
        sum(d.get("water", 0) for d in user_logs.values()) / days if days else 0
    )
    avg_cal = (
        sum(d.get("total_calories", 0) for d in user_logs.values()) / days
        if days
        else 0
    )
    return {
        "days_logged": days,
        "water_met": water_met,
        "cal_met": cal_met,
        "perfect": perfect,
        "avg_water": round(avg_water, 2),
        "avg_cal": round(avg_cal, 0),
    }


# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="30-Day Fitness Challenge",
    page_icon="💪",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("💪 30-Day Fitness Challenge Tracker")
st.caption("Goal: ≤ 1 700 cal/day  •  ≥ 3 L water/day  •  30 days")

data = load_data()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Setup")

    if not data["start_date"]:
        st.subheader("Challenge Start Date")
        start_date_input = st.date_input("Start date", value=date.today())
        if st.button("Set Start Date"):
            data["start_date"] = start_date_input.strftime("%Y-%m-%d")
            save_data(data)
            st.success("Start date saved!")
            st.experimental_rerun()
    else:
        current_day = get_current_day(data["start_date"])
        days_left = CHALLENGE_DAYS - current_day + 1
        st.success(f"Challenge started: **{data['start_date']}**")
        st.metric("Today", f"Day {current_day} / {CHALLENGE_DAYS}")
        st.caption(f"{days_left} day(s) remaining")
        if st.button("Reset start date"):
            data["start_date"] = None
            save_data(data)
            st.experimental_rerun()

    st.markdown("---")

    st.subheader("👥 Participants")
    new_user = st.text_input("Name", placeholder="Add a participant…")
    if st.button("Add participant") and new_user.strip():
        name = new_user.strip()
        if name not in data["users"]:
            data["users"].append(name)
            data["logs"].setdefault(name, {})
            save_data(data)
            st.success(f"Added {name}!")
            st.experimental_rerun()
        else:
            st.warning("Already added.")

    if data["users"]:
        st.write("**Participants:**")
        for u in data["users"]:
            col_a, col_b = st.columns([3, 1])
            col_a.write(f"• {u}")
            if col_b.button("✕", key=f"del_{u}"):
                data["users"].remove(u)
                data["logs"].pop(u, None)
                save_data(data)
                st.experimental_rerun()

# ── Guards ────────────────────────────────────────────────────────────────────
if not data["start_date"]:
    st.info("👈 Set the challenge start date in the sidebar to begin.")
    st.stop()

if not data["users"]:
    st.info("👈 Add at least one participant in the sidebar.")
    st.stop()

current_day = get_current_day(data["start_date"])

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_log, tab_progress, tab_board = st.tabs(
    ["📝 Log Day", "📊 My Progress", "🏆 Leaderboard"]
)

# ── Tab 1: Log Day ────────────────────────────────────────────────────────────
with tab_log:
    st.header("Log Your Day")

    # Selectors at top level (no outer columns — avoids nested-column error)
    sel1, sel2 = st.columns(2)
    selected_user = sel1.selectbox("Participant", data["users"])
    day_range = list(range(1, min(current_day + 1, CHALLENGE_DAYS + 1)))
    selected_day = sel2.selectbox(
        "Day",
        day_range,
        index=len(day_range) - 1,
        format_func=lambda x: f"Day {x}",
    )

    log_date = date_for_day(data["start_date"], selected_day)
    date_key = log_date.strftime("%Y-%m-%d")
    existing = data["logs"].get(selected_user, {}).get(date_key, {})

    st.subheader(f"📅 {log_date.strftime('%A, %B %d %Y')} — Day {selected_day}")

    # Form at top level — columns inside a top-level form are fine
    with st.form("log_form", clear_on_submit=False):
        st.markdown("#### 💧 Water Intake")
        water = st.slider(
            "Litres consumed",
            0.0,
            5.0,
            float(existing.get("water", 0.0)),
            0.25,
        )
        water_pct = min(water / WATER_GOAL, 1.0)
        st.progress(water_pct)
        st.caption(f"{water} L  /  {WATER_GOAL} L goal")

        st.markdown("#### 🍽️ Meals")

        # Breakfast
        st.markdown("**🌅 Breakfast**")
        bf_c1, bf_c2 = st.columns([3, 1])
        bf_food = bf_c1.text_input("Breakfast food", value=existing.get("breakfast", {}).get("food", ""), key="bf_food", placeholder="e.g. Oatmeal with banana")
        bf_cal = bf_c2.number_input("kcal", min_value=0, max_value=3000, value=existing.get("breakfast", {}).get("calories", 0), step=10, key="bf_cal")

        # Lunch
        st.markdown("**☀️ Lunch**")
        lu_c1, lu_c2 = st.columns([3, 1])
        lu_food = lu_c1.text_input("Lunch food", value=existing.get("lunch", {}).get("food", ""), key="lu_food", placeholder="e.g. Chicken salad")
        lu_cal = lu_c2.number_input("kcal", min_value=0, max_value=3000, value=existing.get("lunch", {}).get("calories", 0), step=10, key="lu_cal")

        # Dinner
        st.markdown("**🌙 Dinner**")
        di_c1, di_c2 = st.columns([3, 1])
        di_food = di_c1.text_input("Dinner food", value=existing.get("dinner", {}).get("food", ""), key="di_food", placeholder="e.g. Grilled salmon")
        di_cal = di_c2.number_input("kcal", min_value=0, max_value=3000, value=existing.get("dinner", {}).get("calories", 0), step=10, key="di_cal")

        # Snacks
        st.markdown("**🍎 Snacks (optional)**")
        sn_c1, sn_c2 = st.columns([3, 1])
        sn_food = sn_c1.text_input("Snacks", value=existing.get("snacks", {}).get("food", ""), key="sn_food", placeholder="e.g. Apple, nuts")
        sn_cal = sn_c2.number_input("kcal", min_value=0, max_value=1000, value=existing.get("snacks", {}).get("calories", 0), step=10, key="sn_cal")

        total_cal = bf_cal + lu_cal + di_cal + sn_cal
        cal_pct = min(total_cal / CALORIE_LIMIT, 1.0)
        cal_label = f"{total_cal} kcal  /  {CALORIE_LIMIT} kcal limit"
        if total_cal > CALORIE_LIMIT:
            cal_label += "  ⚠️ OVER LIMIT"
        st.progress(cal_pct)
        st.caption(cal_label)

        saved = st.form_submit_button("💾 Save Log")

        if saved:
            entry = {
                "water": water,
                "breakfast": {"food": bf_food, "calories": bf_cal},
                "lunch": {"food": lu_food, "calories": lu_cal},
                "dinner": {"food": di_food, "calories": di_cal},
                "snacks": {"food": sn_food, "calories": sn_cal},
                "total_calories": total_cal,
            }
            data["logs"].setdefault(selected_user, {})[date_key] = entry
            save_data(data)
            st.success("✅ Saved!")
            water_icon = "✅" if water >= WATER_GOAL else "❌"
            cal_icon = (
                "✅"
                if 0 < total_cal <= CALORIE_LIMIT
                else ("❌" if total_cal > CALORIE_LIMIT else "—")
            )
            st.info(
                f"{water_icon} Water: **{water} L**     {cal_icon} Calories: **{total_cal} kcal**"
            )

# ── Tab 2: My Progress ────────────────────────────────────────────────────────
with tab_progress:
    st.header("My Progress")

    selected_user_p = st.selectbox("Participant", data["users"], key="prog_user")
    user_logs = data["logs"].get(selected_user_p, {})
    stats = user_stats(user_logs)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Days Logged", f"{stats['days_logged']} / {current_day}")
    c2.metric("Perfect Days", f"{stats['perfect']} / {CHALLENGE_DAYS}")
    c3.metric("Avg Water", f"{stats['avg_water']} L")
    c4.metric("Avg Calories", f"{int(stats['avg_cal'])} kcal")

    overall_pct = stats["perfect"] / CHALLENGE_DAYS
    st.progress(overall_pct)
    st.caption(f"Challenge completion: {stats['perfect']} perfect days")

    st.markdown("---")
    st.subheader("Day-by-Day Breakdown")

    for day_num in range(1, current_day + 1):
        log_date = date_for_day(data["start_date"], day_num)
        dk = log_date.strftime("%Y-%m-%d")
        dl = user_logs.get(dk)

        if dl:
            w = dl.get("water", 0)
            cal = dl.get("total_calories", 0)
            w_ok = w >= WATER_GOAL
            c_ok = 0 < cal <= CALORIE_LIMIT
            badge = "✅" if (w_ok and c_ok) else ("⚠️" if (w_ok or c_ok) else "❌")
            label = f"{badge}  Day {day_num} — {log_date.strftime('%b %d')}   |   💧 {w} L   |   🔥 {cal} kcal"
        else:
            label = f"⬜  Day {day_num} — {log_date.strftime('%b %d')}   |   not logged"

        with st.expander(label):
            if dl:
                pc1, pc2 = st.columns(2)
                with pc1:
                    st.write("**💧 Water**")
                    st.progress(min(dl.get("water", 0) / WATER_GOAL, 1.0))
                    st.caption(f"{dl.get('water', 0)} L / {WATER_GOAL} L")
                with pc2:
                    st.write("**🔥 Calories**")
                    st.progress(
                        min(dl.get("total_calories", 0) / CALORIE_LIMIT, 1.0)
                    )
                    st.caption(
                        f"{dl.get('total_calories', 0)} / {CALORIE_LIMIT} kcal"
                    )

                meals = [
                    ("🌅 Breakfast", dl.get("breakfast", {})),
                    ("☀️  Lunch", dl.get("lunch", {})),
                    ("🌙 Dinner", dl.get("dinner", {})),
                    ("🍎 Snacks", dl.get("snacks", {})),
                ]
                st.write("**Meals:**")
                for m_name, m_data in meals:
                    if m_data.get("food"):
                        st.write(
                            f"• {m_name}: {m_data['food']}  ({m_data.get('calories', 0)} kcal)"
                        )
            else:
                st.write("No data logged for this day.")

# ── Tab 3: Leaderboard ────────────────────────────────────────────────────────
with tab_board:
    st.header("🏆 Leaderboard")
    st.caption("Ranked by perfect days (both water ≥ 3 L and calories ≤ 1 700)")

    board = []
    for u in data["users"]:
        s = user_stats(data["logs"].get(u, {}))
        board.append({"user": u, **s})

    board.sort(
        key=lambda x: (
            x["perfect"],
            x["water_met"],
            -x["avg_cal"] if x["avg_cal"] > 0 else 0,
        ),
        reverse=True,
    )

    medals = ["🥇", "🥈", "🥉"]

    for i, entry in enumerate(board):
        medal = medals[i] if i < 3 else f"#{i + 1}"

        with st.container():
            h1, h2, h3, h4, h5, h6 = st.columns([0.4, 2, 1.2, 1.2, 1.2, 1.2])
            h1.markdown(f"## {medal}")
            h2.markdown(f"### {entry['user']}")
            h3.metric("Perfect Days", entry["perfect"])
            h4.metric("Water Goals", entry["water_met"])
            h5.metric("Avg Water", f"{entry['avg_water']} L")
            h6.metric("Avg Calories", f"{int(entry['avg_cal'])}")

            if entry["days_logged"] > 0:
                pct = entry["perfect"] / CHALLENGE_DAYS
                st.progress(pct)
                st.caption(
                    f"{entry['days_logged']} days logged  •  {entry['perfect']} perfect days"
                )
            else:
                st.caption("No data logged yet.")

            st.markdown("---")
