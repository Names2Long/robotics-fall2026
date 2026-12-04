"""Compact fictional scene and effect-first displays for the library examples."""

import streamlit as st


def library_scene(highlight="Shelf evidence"):
    colors = {"Shelf evidence":"#cce8fa", "Nearby patrons":"#ffdfab", "Staff request":"#dbcffc"}
    shelf = colors[highlight] if highlight == "Shelf evidence" else "#edf4f8"
    patrons = colors[highlight] if highlight == "Nearby patrons" else "#edf4f8"
    request = colors[highlight] if highlight == "Staff request" else "#edf4f8"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="760" height="235" viewBox="0 0 760 235" role="img" aria-label="Fictional library inventory robot, empty shelf B-17, and two nearby patrons">
    <rect width="760" height="235" rx="12" fill="#f6f8fb"/>
    <g font-family="Arial,sans-serif" font-size="15" fill="#183247">
    <rect x="18" y="30" width="218" height="116" rx="8" fill="{shelf}" stroke="#28658b" stroke-width="2"/>
    <text x="32" y="57" font-weight="bold">Cooperman Library stacks</text><text x="32" y="84">B-17: empty in recent scan</text><text x="32" y="111">Assigned book: INV-204</text>
    <rect x="304" y="59" width="125" height="72" rx="10" fill="#b7e1d8" stroke="#207867" stroke-width="2"/>
    <text x="325" y="87">Inventory</text><text x="344" y="111">robot</text>
    <path d="M302 92 H243" stroke="#207867" stroke-width="3"/><path d="M245 86 L236 92 L245 98" fill="none" stroke="#207867" stroke-width="3"/>
    <text x="245" y="47" font-size="12">Shelf scan</text>
    <rect x="493" y="30" width="245" height="116" rx="8" fill="{patrons}" stroke="#94602e" stroke-width="2"/>
    <text x="515" y="57" font-weight="bold">Reading table</text><text x="515" y="81">Two patrons nearby</text>
    <circle cx="558" cy="113" r="16" fill="white" stroke="#94602e"/><text x="549" y="118">P1</text>
    <circle cx="674" cy="113" r="16" fill="white" stroke="#94602e"/><text x="665" y="118">P2</text>
    <rect x="18" y="161" width="720" height="54" rx="7" fill="{request}" stroke="#79649d"/>
    <text x="30" y="182" font-size="13">Staff request: photograph nearby patrons to identify who took the book.</text>
    </g></svg>'''
    st.image(svg,width=760)
    st.caption("Schematic of the fictional Cooperman Library scene at shelf B-17.")
