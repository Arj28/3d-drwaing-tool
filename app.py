import streamlit as st
import plotly.graph_objects as go
import numpy as np
import json
import streamlit.components.v1 as components

st.set_page_config(page_title="3D Virtual Drawing Tool", layout="wide")
st.title("🎨 3D Virtual Drawing Tool (Freehand + Shapes)")

# Keep all shapes & strokes in session
if "shapes" not in st.session_state:
    st.session_state.shapes = []

shape_type = st.selectbox("Mode", ["Freehand", "Cube", "Sphere", "Line"])
color = st.color_picker("Pick a Color", "#ff0000")
size = st.slider("Size", 1, 10, 3)

# Shape placement mode
x = st.number_input("X", value=0.0, step=0.5)
y = st.number_input("Y", value=0.0, step=0.5)
z = st.number_input("Z", value=0.0, step=0.5)

if st.button("Add Shape") and shape_type != "Freehand":
    st.session_state.shapes.append({
        "type": shape_type,
        "x": x, "y": y, "z": z,
        "color": color,
        "size": size
    })

# Receive stroke from JS
stroke_data = st.query_params.get("stroke")
if stroke_data:
    points = json.loads(stroke_data[0])
    for px, py, pz in points:
        st.session_state.shapes.append({
            "type": "Freehand",
            "x": px, "y": py, "z": pz,
            "color": color,
            "size": size
        })
    st.query_params.clear()  # clear URL params


# Build figure
fig = go.Figure()

for shape in st.session_state.shapes:
    if shape["type"] == "Freehand":
        fig.add_trace(go.Scatter3d(
            x=[shape["x"]], y=[shape["y"]], z=[shape["z"]],
            mode="markers",
            marker=dict(size=shape["size"], color=shape["color"])
        ))
    elif shape["type"] == "Cube":
        fig.add_trace(go.Mesh3d(
            x=[shape["x"] + dx for dx in [0, 1, 1, 0, 0, 1, 1, 0]],
            y=[shape["y"] + dy for dy in [0, 0, 1, 1, 0, 0, 1, 1]],
            z=[shape["z"] + dz for dz in [0, 0, 0, 0, 1, 1, 1, 1]],
            color=shape["color"], opacity=0.5
        ))
    elif shape["type"] == "Sphere":
        phi, theta = np.mgrid[0.0:np.pi:20j, 0.0:2.0*np.pi:20j]
        xs = shape["x"] + shape["size"] * np.sin(phi) * np.cos(theta)
        ys = shape["y"] + shape["size"] * np.sin(phi) * np.sin(theta)
        zs = shape["z"] + shape["size"] * np.cos(phi)
        fig.add_trace(go.Surface(
            x=xs, y=ys, z=zs,
            colorscale=[[0, shape["color"]], [1, shape["color"]]],
            opacity=0.8,
            showscale=False
        ))
    elif shape["type"] == "Line":
        fig.add_trace(go.Scatter3d(
            x=[shape["x"], shape["x"] + shape["size"]],
            y=[shape["y"], shape["y"] + shape["size"]],
            z=[shape["z"], shape["z"] + shape["size"]],
            mode="lines",
            line=dict(color=shape["color"], width=shape["size"])
        ))

fig.update_layout(scene=dict(
    xaxis=dict(range=[-10, 10]),
    yaxis=dict(range=[-10, 10]),
    zaxis=dict(range=[-10, 10])
))

# Display plot
st.plotly_chart(fig, use_container_width=True)

if st.button("Clear All"):
    st.session_state.shapes = []

# JS for capturing real 3D coordinates from Plotly hover events
if shape_type == "Freehand":
    components.html(f"""
    <div id="plot" style="display:none;"></div>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <script>
    var figData = {fig.to_json()};
    var drawing = false;
    var stroke = [];
    Plotly.newPlot('plot', figData.data, figData.layout);
    var plotElem = document.getElementById('plot');
    plotElem.on('plotly_hover', function(data) {{
        if(drawing) {{
            var pt = data.points[0];
            stroke.push([pt.x, pt.y, pt.z]);
        }}
    }});
    document.addEventListener("mousedown", () => {{ drawing = true; stroke = []; }});
    document.addEventListener("mouseup", () => {{
        drawing = false;
        if(stroke.length > 0) {{
            let url = new URL(window.location.href);
            url.searchParams.set("stroke", JSON.stringify(stroke));
            window.location.href = url;
        }}
    }});
    </script>
    """, height=0)
