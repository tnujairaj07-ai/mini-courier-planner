"""app.py - Friendly web interface for the Mini-Courier Planner.

Run with:  streamlit run app.py
Uses the existing algorithms (algorithms.py) through plan() and validate() in main.py.
"""
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st

from main import plan, validate

BASE = Path(__file__).parent
SAMPLE = BASE / "data" / "sample.json"

st.set_page_config(page_title="Mini-Courier Planner", page_icon="📦", layout="wide")


# ---------- data helpers ----------
def data_to_db(data):
    """Dataset (graph as nested dict) -> simple editable lists."""
    seen, roads = set(), []
    for u, nbrs in data["graph"].items():
        for v, km in nbrs.items():
            key = frozenset((u, v))
            if key not in seen:
                seen.add(key)
                roads.append([u, v, km])
    return {
        "capacity": data["capacity"],
        "depot": data["depot"],
        "locations": list(data["graph"]),
        "roads": roads,
        "parcels": [dict(p) for p in data["parcels"]],
    }


def db_to_data(db):
    """Editable lists -> dataset format that plan() expects."""
    graph = {loc: {} for loc in db["locations"]}
    for u, v, km in db["roads"]:
        graph[u][v] = km
        graph[v][u] = km
    return {
        "capacity": int(db["capacity"]),
        "depot": db["depot"],
        "parcels": db["parcels"],
        "graph": graph,
    }


def next_parcel_id(db):
    used = {p["id"] for p in db["parcels"]}
    i = 1
    while f"P{i}" in used:
        i += 1
    return f"P{i}"

def pick_place(typed, picked):
    """Typed name wins; otherwise use the dropdown choice."""
    return typed.strip() or picked


def ensure_place(db, name):
    """Create the place if it does not exist yet."""
    if name not in db["locations"]:
        db["locations"].append(name)

# ---------- state helpers ----------
def init_state():
    if "db" not in st.session_state:
        st.session_state.db = data_to_db(json.loads(SAMPLE.read_text(encoding="utf-8")))
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("flash", None)
    st.session_state.setdefault("loaded_tag", None)


def changed():
    st.session_state.result = None  # old plan is no longer valid


def done(message):
    st.session_state.flash = message
    changed()
    st.rerun()


# ---------- drawing ----------
def draw_graph(db, result=None):
    locs = db["locations"]
    n = len(locs)
    pos = {loc: (math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n))
           for i, loc in enumerate(locs)}
    route_edges, stops = set(), set()
    if result:
        for leg in result["legs"]:
            stops.add(leg["target"])
            path = leg["path"]
            for x, y in zip(path, path[1:]):
                route_edges.add(frozenset((x, y)))

    size = max(5, min(12, 3.5 + n * 0.45))
    fig, ax = plt.subplots(figsize=(size, size * 0.85))
    for u, v, km in db["roads"]:
        hot = frozenset((u, v)) in route_edges
        (x1, y1), (x2, y2) = pos[u], pos[v]
        ax.plot([x1, x2], [y1, y2], color="crimson" if hot else "lightgray",
                lw=3 if hot else 1.5, zorder=1)
        ax.text((x1 + x2) / 2, (y1 + y2) / 2, f"{km:g}", fontsize=8, ha="center",
                va="center", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    for loc, (x, y) in pos.items():
        color = "gold" if loc == db["depot"] else "lightgreen" if loc in stops else "lightblue"
        ax.scatter([x], [y], s=900, c=color, edgecolors="black", zorder=2)
        ax.text(x, y, loc, ha="center", va="center", fontsize=9, fontweight="bold", zorder=3)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig


def show_map(db, result=None):
    fig = draw_graph(db, result)
    st.pyplot(fig)
    plt.close(fig)
    st.caption("Gold = depot, green = delivery stop, blue = other place, red lines = route used.")


# ---------- result display ----------
def route_steps(db, r):
    by_stop = {}
    for p in r["selected"]:
        by_stop.setdefault(p["destination"], []).append(p["id"])
    depot = db["depot"]
    start = f"Start at **{depot}**"
    if depot in by_stop:
        start += f" (deliver {', '.join(by_stop[depot])} here)"
    steps, n = [start], 0
    for leg in r["legs"]:
        target, d, path = leg["target"], leg["distance"], leg["path"]
        via = " → ".join(path)
        if target == depot:
            steps.append(f"Return to **{depot}** - {d:g} km, via {via}")
        else:
            n += 1
            steps.append(f"Stop {n}: go to **{target}** - {d:g} km, via {via}. "
                         f"Deliver {', '.join(by_stop[target])}")
    return steps


def summary_text(db, r):
    lines = ["MINI-COURIER PLAN", "=" * 40,
             f"Depot: {db['depot']}   Capacity: {db['capacity']} kg", "",
             "Load these parcels:"]
    for p in r["selected"]:
        lines.append(f"  {p['id']} -> {p['destination']} ({p['weight']} kg, importance {p['priority']})")
    lines += ["", f"Total weight: {r['weight']} kg   Total importance: {r['score']}", "", "Route:"]
    lines += [f"  {i}. {s.replace('**', '')}" for i, s in enumerate(route_steps(db, r), 1)]
    lines += ["", f"Total distance: {r['distance']:g} km"]
    if r["rejected"]:
        lines += ["", "Cannot be delivered (no road): " + ", ".join(p["id"] for p in r["rejected"])]
    return "\n".join(lines)


def show_result(db, r):
    selected_ids = {p["id"] for p in r["selected"]}
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Parcels loaded", len(r["selected"]))
    c2.metric("Weight used", f"{r['weight']} / {db['capacity']} kg")
    c3.metric("Total importance", r["score"])
    c4.metric("Trip distance", f"{r['distance']:g} km")

    if not r["selected"]:
        st.warning("No parcel could be loaded (nothing fits, or there are no deliverable parcels).")
    else:
        st.subheader("📦 Load these parcels")
        st.dataframe([{"Parcel": p["id"], "Deliver to": p["destination"], "Weight (kg)": p["weight"],
                       "Importance": p["priority"], "Deliver by day": p["deadline"]}
                      for p in r["selected"]], hide_index=True)

    left = [p["id"] for p in r["ordered"] if p["id"] not in selected_ids]
    if left:
        st.info("Not loaded this trip (no room): " + ", ".join(left))
    if r["rejected"]:
        st.warning("Cannot be delivered (no road leads there): "
                   + ", ".join(f"{p['id']} → {p['destination']}" for p in r["rejected"]))

    if r["selected"]:
        st.subheader("🧭 Delivery route")
        st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(route_steps(db, r), 1)))
        show_map(db, r)
        st.download_button("⬇️ Download this plan (text)", summary_text(db, r),
                           file_name="delivery_plan.txt")

    with st.expander("🔧 Technical details (for the viva / report)"):
        st.write("**Parcels after sorting (priority high→low, then earliest deadline):**")
        st.dataframe(r["ordered"], hide_index=True)
        st.write("**Shortest distance from the depot to each place (km):**")
        st.dataframe([{"Place": k, "Distance": "unreachable" if math.isinf(v) else f"{v:g}"}
                      for k, v in sorted(r["depot_distances"].items())], hide_index=True)
        st.write("**Time taken by each step:**")
        st.dataframe([{"Step": k.replace("_ms", "").replace("_", " ").title(),
                       "Time (ms)": round(v, 4)} for k, v in r["timings"].items()], hide_index=True)
        if db["capacity"] <= 60:
            st.write("**Knapsack DP table** (rows = parcels considered, columns = capacity 0, 1, 2, ...):")
            st.dataframe(r["dp"])
        else:
            st.caption("DP table hidden because the capacity is large.")


# ---------- page ----------
init_state()
db = st.session_state.db

st.title("📦 Mini-Courier Planner")
st.write("Add your parcels and roads, press **Plan my delivery**, and get the load list and route.")

with st.sidebar:
    st.header("Trip settings")
    cap = st.number_input("Vehicle capacity (kg)", min_value=0, step=1, value=int(db["capacity"]))
    if int(cap) != db["capacity"]:
        db["capacity"] = int(cap)
        changed()
    depot = st.selectbox("Starting point (depot)", db["locations"],
                         index=db["locations"].index(db["depot"]))
    if depot != db["depot"]:
        db["depot"] = depot
        changed()

    st.divider()
    st.header("Data")
    if st.button("Reset to sample data"):
        st.session_state.db = data_to_db(json.loads(SAMPLE.read_text(encoding="utf-8")))
        done("Sample data loaded.")

    upload = st.file_uploader("Open a saved dataset (.json)", type="json")
    if upload is not None:
        tag = (upload.name, upload.size)
        if tag != st.session_state.loaded_tag:
            new_db = None
            try:
                data = json.load(upload)
                validate(data)
                new_db = data_to_db(data)
            except (ValueError, KeyError, TypeError) as e:
                st.error(f"This file cannot be used: {e}")
                st.session_state.loaded_tag = tag
            if new_db is not None:
                st.session_state.loaded_tag = tag
                st.session_state.db = new_db
                done(f"Loaded {upload.name}.")

    st.download_button("Save current data (.json)", json.dumps(db_to_data(db), indent=2),
                       file_name="my_courier_data.json", mime="application/json")

if st.session_state.flash:
    st.success(st.session_state.flash)
    st.session_state.flash = None

tab_parcels, tab_map, tab_plan = st.tabs(["1️⃣ Parcels", "2️⃣ Places & roads", "3️⃣ Plan delivery"])

# ----- Tab 1: parcels -----
with tab_parcels:
    st.subheader("Add a parcel")
    with st.form("add_parcel", clear_on_submit=True):
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        pid = c1.text_input("Parcel ID (optional)", help="Leave empty for an automatic ID")
        dest_pick = c2.selectbox("Deliver to (pick)", db["locations"])
        dest_new = c3.text_input("...or type a new place",
                                 help="Type any name, e.g. E, F, Sector 9. It is created automatically.")
        weight = c4.number_input("Weight (kg)", min_value=1, step=1, value=1)
        prio = c5.number_input("Importance (0-100)", min_value=0, max_value=100, step=1, value=50,
                               help="Higher = more important")
        day = c6.number_input("Deliver by day", min_value=0, step=1, value=1,
                              help="Smaller = earlier deadline")
        submitted = st.form_submit_button("➕ Add parcel")
    if submitted:
        pid = pid.strip() or next_parcel_id(db)
        dest = pick_place(dest_new, dest_pick)
        if pid in {p["id"] for p in db["parcels"]}:
            st.error(f"A parcel called {pid} already exists. Use a different ID.")
        else:
            is_new = dest not in db["locations"]
            ensure_place(db, dest)
            db["parcels"].append({"id": pid, "destination": dest, "weight": int(weight),
                                  "priority": int(prio), "deadline": int(day)})
            msg = f"Parcel {pid} added."
            if is_new:
                msg += f" New place {dest} created - connect it with a road in tab 2."
            done(msg)

    st.subheader(f"Current parcels ({len(db['parcels'])})")
    if db["parcels"]:
        st.dataframe(db["parcels"], hide_index=True)
        remove = st.multiselect("Remove parcels", [p["id"] for p in db["parcels"]])
        if st.button("🗑️ Remove selected parcels") and remove:
            db["parcels"] = [p for p in db["parcels"] if p["id"] not in remove]
            done("Removed: " + ", ".join(remove))
    else:
        st.info("No parcels yet. Add one above.")

# ----- Tab 2: places and roads -----
with tab_map:
    left_col, right_col = st.columns(2)
    with left_col:
        st.subheader("Add places")
        with st.form("add_place", clear_on_submit=True):
            names = st.text_input("Place name(s), separated by commas",
                                  help="Example: E, F, G, H")
            ok_place = st.form_submit_button("➕ Add place(s)")
        if ok_place:
            wanted = []
            for n_ in names.split(","):
                n_ = n_.strip()
                if n_ and n_ not in wanted:
                    wanted.append(n_)
            if not wanted:
                st.error("Please type at least one name.")
            else:
                new = [x for x in wanted if x not in db["locations"]]
                for x in new:
                    ensure_place(db, x)
                if new:
                    done("Added: " + ", ".join(new) + ". Now connect them with roads.")
                else:
                    st.error("These places already exist.")

        st.subheader("Add or update a road")
        with st.form("add_road", clear_on_submit=True):
            r1, r2 = st.columns(2)
            a_pick = r1.selectbox("From (pick)", db["locations"], key="road_from")
            a_new = r1.text_input("...or type a new place", key="road_from_new")
            b_pick = r2.selectbox("To (pick)", db["locations"], key="road_to")
            b_new = r2.text_input("...or type a new place", key="road_to_new")
            km = st.number_input("Distance (km)", min_value=0.1, step=0.5, value=1.0)
            ok_road = st.form_submit_button("➕ Save road")
        if ok_road:
            a = pick_place(a_new, a_pick)
            b = pick_place(b_new, b_pick)
            if a == b:
                st.error("Choose two different places.")
            else:
                ensure_place(db, a)
                ensure_place(db, b)
                for road in db["roads"]:
                    if {road[0], road[1]} == {a, b}:
                        road[2] = float(km)
                        break
                else:
                    db["roads"].append([a, b, float(km)])
                done(f"Road {a} – {b} saved ({km:g} km).")

    with right_col:
        st.subheader("Roads")
        st.dataframe([{"From": u, "To": v, "Distance (km)": km} for u, v, km in db["roads"]],
                     hide_index=True)
        labels = {f"{u} – {v} ({km:g} km)": i for i, (u, v, km) in enumerate(db["roads"])}
        drop = st.multiselect("Remove roads", list(labels))
        if st.button("🗑️ Remove selected roads") and drop:
            gone = {labels[x] for x in drop}
            db["roads"] = [r_ for i, r_ in enumerate(db["roads"]) if i not in gone]
            done("Roads removed.")

        used = {p["destination"] for p in db["parcels"]}
        removable = [x for x in db["locations"] if x != db["depot"] and x not in used]
        if removable:
            gone_place = st.selectbox("Remove a place (only if no parcel goes there)", removable)
            if st.button("🗑️ Remove place"):
                db["locations"].remove(gone_place)
                db["roads"] = [r_ for r_ in db["roads"] if gone_place not in (r_[0], r_[1])]
                done(f"Place {gone_place} removed.")

    connected = {x for u, v, _ in db["roads"] for x in (u, v)}
    lonely = [x for x in db["locations"] if x not in connected and len(db["locations"]) > 1]
    if lonely:
        st.warning("These places have no road, so parcels for them cannot be delivered: "
                   + ", ".join(lonely))
    with st.expander("🗺️ Show map", expanded=True):
        show_map(db)

# ----- Tab 3: plan -----
with tab_plan:
    if st.button("🚚 Plan my delivery", type="primary"):
        try:
            st.session_state.result = plan(db_to_data(db))
        except ValueError as e:
            st.session_state.result = None
            st.error(f"Please fix this first: {e}")
    if st.session_state.result is not None:
        show_result(db, st.session_state.result)
    else:
        st.info("Add your parcels and roads, then press the button.")