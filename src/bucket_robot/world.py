"""Generate the assignment world from the same geometry used for measurement."""

from .arena import walls


def vrml_vector(values):
    """Format a Python sequence as a whitespace-separated VRML vector."""
    return " ".join(str(value) for value in values)


def bucket_node(index, point, cfg):
    """Create a physical bucket at the specified initial planar position."""
    x, y = point
    height = cfg["bucket_height_m"]
    return f"""DEF BUCKET_{index} Bucket {{
  name "orange bucket {index}"
  translation {x} {y} {height / 2}
  radius {cfg["bucket_radius_m"]}
  height {height}
  mass {cfg["bucket_mass_kg"]}
}}"""


def render_world(config):
    """Return the ENU world with a supervisor e-puck and the shared wall PROTO."""
    cfg = config["simulation"]
    camera_width, camera_height = config["sensors"]["camera_size_px"]
    floor_width = 2 * (cfg["half_width_m"] + cfg["floor_apron_m"])
    world = f"""#VRML_SIM R2025a utf8

EXTERNPROTO "../protos/ArenaWall.proto"
IMPORTABLE EXTERNPROTO "../protos/Bucket.proto"
EXTERNPROTO "../.webots-assets/projects/robots/gctronic/e-puck/protos/E-puckAssignment.proto"

WorldInfo {{
  title "Evolved bucket-clearing robot"
  coordinateSystem "ENU"
  basicTimeStep {cfg["physics_ms"]}
  randomSeed {cfg["physics_seed"]}
  optimalThreadCount 1
  contactProperties [
    ContactProperties {{
      material1 "arena floor"
      material2 "bucket"
      coulombFriction [ {cfg["bucket_floor_friction"]} ]
      bounce 0
      bumpSound ""
      rollSound ""
      slideSound ""
    }}
  ]
}}
Viewpoint {{
  orientation -0.48091202 0.48091202 0.73310795 1.87638815
  position 0 -2.35 5.41
}}
DirectionalLight {{
  ambientIntensity 0.35
  direction 0.3 0.4 -1
  intensity 0.55
}}
PointLight {{
  attenuation {vrml_vector(cfg["light_attenuation"])}
  color {vrml_vector(cfg["light_color"])}
  intensity {cfg["light_intensity"]}
  location {vrml_vector(cfg["light_location_m"])}
  radius 4
}}
Solid {{
  translation 0 0 -0.025
  name "arena floor and exit apron"
  contactMaterial "arena floor"
  children [
    Shape {{
      appearance PBRAppearance {{
        baseColor 0.38 0.41 0.43
        metalness 0
        roughness 0.95
      }}
      geometry DEF FLOOR Box {{
        size {floor_width} {floor_width} 0.05
      }}
    }}
  ]
  boundingObject USE FLOOR
}}
"""
    height = cfg["wall_height_m"]
    for wall in walls(cfg):
        world += f"""ArenaWall {{
  name "{wall.name}"
  translation {wall.x} {wall.y} {height / 2}
  size {wall.width} {wall.depth} {height}
}}
"""
    return world + f"""DEF EPISODE_ROBOT E-puckAssignment {{
  translation {vrml_vector((*cfg["fixed_robot_xy"], 0))}
  controller "bucket_episode"
  supervisor TRUE
  window "<none>"
  camera_width {camera_width}
  camera_height {camera_height}
}}
"""
