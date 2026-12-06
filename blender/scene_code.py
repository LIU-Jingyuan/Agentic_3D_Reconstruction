import bpy
import math
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100


def make_material(name, base_color, roughness=0.7, noise_scale=None, color2=None,
                  noise_detail=2.0, bump_strength=0.0, specular=0.35,
                  ramp_low=0.18, ramp_high=0.82, noise_roughness=0.72, distortion=0.22):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (base_color[0], base_color[1], base_color[2], 1.0)
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        elif "Specular" in bsdf.inputs:
            bsdf.inputs["Specular"].default_value = specular

    if noise_scale is not None and bsdf:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        if "Detail" in noise.inputs:
            noise.inputs["Detail"].default_value = noise_detail
        if "Roughness" in noise.inputs:
            noise.inputs["Roughness"].default_value = noise_roughness
        if "Distortion" in noise.inputs:
            noise.inputs["Distortion"].default_value = distortion

        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = ramp_low
        ramp.color_ramp.elements[0].color = (base_color[0], base_color[1], base_color[2], 1.0)
        ramp.color_ramp.elements[1].position = ramp_high
        if color2 is None:
            color2 = base_color
        ramp.color_ramp.elements[1].color = (color2[0], color2[1], color2[2], 1.0)

        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        if bump_strength > 0.0:
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_strength
            links.new(noise.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_gradient_material(name, bottom_color, mid_color, top_color, roughness=0.55,
                           noise_scale=7.0, noise_strength=0.10, specular=0.12,
                           bump_strength=0.12):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf:
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        elif "Specular" in bsdf.inputs:
            bsdf.inputs["Specular"].default_value = specular

    texcoord = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    ramp = nodes.new("ShaderNodeValToRGB")

    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (bottom_color[0], bottom_color[1], bottom_color[2], 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (top_color[0], top_color[1], top_color[2], 1.0)
    mid = ramp.color_ramp.elements.new(0.55)
    mid.color = (mid_color[0], mid_color[1], mid_color[2], 1.0)

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    if "Detail" in noise.inputs:
        noise.inputs["Detail"].default_value = 6.0
    if "Roughness" in noise.inputs:
        noise.inputs["Roughness"].default_value = 0.65
    if "Distortion" in noise.inputs:
        noise.inputs["Distortion"].default_value = 0.25

    math_mul = nodes.new("ShaderNodeMath")
    math_mul.operation = 'MULTIPLY'
    math_mul.inputs[1].default_value = noise_strength

    math_add = nodes.new("ShaderNodeMath")
    math_add.operation = 'ADD'

    links.new(texcoord.outputs["Generated"], separate.inputs["Vector"])
    links.new(texcoord.outputs["Generated"], noise.inputs["Vector"])
    links.new(separate.outputs["Z"], math_add.inputs[0])
    links.new(noise.outputs["Fac"], math_mul.inputs[0])
    links.new(math_mul.outputs[0], math_add.inputs[1])
    links.new(math_add.outputs[0], ramp.inputs["Fac"])

    if bsdf:
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        if bump_strength > 0.0:
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_strength
            links.new(noise.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def set_material(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def shade_smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


def add_uv_sphere(name, loc, scale, mat, segments=48, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1.0, location=loc
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    set_material(obj, mat)
    shade_smooth(obj)
    return obj


def add_cylinder(name, loc, radius, depth, mat, vertices=64, rotation=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    set_material(obj, mat)
    return obj


def add_cone(name, loc, radius1, radius2, depth, mat, vertices=48):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius1, radius2=radius2, depth=depth, location=loc
    )
    obj = bpy.context.active_object
    obj.name = name
    set_material(obj, mat)
    shade_smooth(obj)
    return obj


def add_torus(name, loc, major_radius, minor_radius, mat, rotation=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(
        location=loc,
        rotation=rotation,
        major_radius=major_radius,
        minor_radius=minor_radius,
        major_segments=64,
        minor_segments=16
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    set_material(obj, mat)
    shade_smooth(obj)
    return obj


def add_pear_mesh(name, loc, base_radius, height, mat, rotation=(0, 0, 0), segments=40):
    profile = [
        (0.04, 0.32), (0.12, 0.65), (0.24, 0.92), (0.36, 1.00),
        (0.52, 0.90), (0.68, 0.68), (0.80, 0.44), (0.90, 0.24),
        (0.97, 0.10)
    ]
    verts = []
    rings = []
    for t, rf in profile:
        z = (t - 0.5) * height
        r = base_radius * rf
        ring = []
        for j in range(segments):
            theta = 2.0 * math.pi * j / segments
            ring.append(len(verts))
            verts.append((r * math.cos(theta), r * math.sin(theta), z))
        rings.append(ring)

    bottom_pole = len(verts)
    verts.append((0.0, 0.0, -height * 0.5))
    top_pole = len(verts)
    verts.append((0.0, 0.0, height * 0.5))

    faces = []
    for j in range(segments):
        jn = (j + 1) % segments
        faces.append((bottom_pole, rings[0][jn], rings[0][j]))

    for i in range(len(rings) - 1):
        for j in range(segments):
            jn = (j + 1) % segments
            faces.append((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))

    for j in range(segments):
        jn = (j + 1) % segments
        faces.append((top_pole, rings[-1][j], rings[-1][jn]))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rotation
    set_material(obj, mat)
    shade_smooth(obj)
    return obj


def add_stem_direction(name, base_pos, height, radius, direction, mat):
    direction = Vector(direction).normalized()
    center = Vector(base_pos) + direction * (height * 0.5)
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(direction).to_euler()
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=12, radius=radius, depth=height, location=center, rotation=rot
    )
    obj = bpy.context.active_object
    obj.name = name
    set_material(obj, mat)
    return obj


def add_area_light(name, loc, energy, size, target, color=(1.0, 1.0, 1.0)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    light_obj = bpy.context.active_object
    light_obj.name = name
    light_obj.data.energy = energy
    light_obj.data.shape = 'SQUARE'
    light_obj.data.size = size
    light_obj.data.color = color
    if hasattr(light_obj.data, "use_shadow"):
        light_obj.data.use_shadow = True
    look_at(light_obj, target)
    return light_obj


mat_wall = make_material(
    "Back_Wall_PaleBlueGreen_Mottled", (0.40, 0.53, 0.51), 0.95,
    noise_scale=10.0, color2=(0.76, 0.82, 0.78), noise_detail=10.0,
    bump_strength=0.55, specular=0.10, ramp_low=0.24, ramp_high=0.76,
    noise_roughness=0.68, distortion=0.28
)
mat_table = make_material(
    "Table_WarmRedBrown", (0.19, 0.065, 0.025), 0.96,
    noise_scale=14.0, color2=(0.50, 0.22, 0.09), noise_detail=12.0,
    bump_strength=0.65, specular=0.08, ramp_low=0.28, ramp_high=0.72,
    noise_roughness=0.72, distortion=0.30
)
mat_jug = make_material(
    "Jug_GreyGreen_Mottled", (0.14, 0.15, 0.12), 0.80,
    noise_scale=5.5, color2=(0.60, 0.59, 0.47), noise_detail=10.0,
    bump_strength=0.65, specular=0.10, ramp_low=0.25, ramp_high=0.75,
    noise_roughness=0.70, distortion=0.25
)
mat_jug_rim = make_material(
    "Jug_Rim_DarkWeathered", (0.35, 0.12, 0.05), 0.88,
    noise_scale=5.0, color2=(0.11, 0.035, 0.012), noise_detail=4.0,
    bump_strength=0.25, specular=0.12, ramp_low=0.30, ramp_high=0.70
)
mat_mouth_dark = make_material(
    "Jug_Mouth_Dark", (0.018, 0.012, 0.008), 0.90,
    noise_scale=5.0, color2=(0.004, 0.002, 0.001), noise_detail=2.0,
    bump_strength=0.05, specular=0.08
)
mat_plate = make_material(
    "Plate_OffWhite", (0.90, 0.87, 0.76), 0.64,
    noise_scale=10.0, color2=(0.55, 0.56, 0.48), noise_detail=5.0,
    bump_strength=0.05, specular=0.18, ramp_low=0.25, ramp_high=0.75
)
mat_apple_green = make_material(
    "Apple_Green", (0.07, 0.26, 0.015), 0.62,
    noise_scale=7.0, color2=(0.48, 0.66, 0.06), noise_detail=6.0,
    bump_strength=0.16, specular=0.12, ramp_low=0.25, ramp_high=0.75
)
mat_apple_light_green = make_material(
    "Apple_DeepOlive", (0.04, 0.10, 0.008), 0.64,
    noise_scale=8.0, color2=(0.46, 0.50, 0.045), noise_detail=7.0,
    bump_strength=0.18, specular=0.10, ramp_low=0.25, ramp_high=0.75
)
mat_pear_green = make_material(
    "Pear_GreenYellow", (0.30, 0.50, 0.02), 0.62,
    noise_scale=6.0, color2=(0.90, 0.72, 0.08), noise_detail=6.0,
    bump_strength=0.15, specular=0.12, ramp_low=0.25, ramp_high=0.75
)
mat_pear_center = make_gradient_material(
    "Pear_Center_OrangeYellow", (0.85, 0.035, 0.002), (0.95, 0.24, 0.005), (0.95, 0.82, 0.05),
    roughness=0.66, noise_scale=6.0, noise_strength=0.24, specular=0.10, bump_strength=0.12
)
mat_right_pear = make_gradient_material(
    "Right_Pear_Green_Yellow", (0.03, 0.16, 0.006), (0.30, 0.55, 0.02), (0.92, 0.62, 0.06),
    roughness=0.66, noise_scale=6.0, noise_strength=0.18, specular=0.10, bump_strength=0.12
)
mat_stem = make_material(
    "Stem_Brown", (0.18, 0.07, 0.02), 0.85,
    noise_scale=8.0, color2=(0.06, 0.02, 0.01), noise_detail=3.0,
    bump_strength=0.10, specular=0.10, ramp_low=0.20, ramp_high=0.80
)

world = bpy.data.worlds.new("StillLifeWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.22, 0.27, 0.30, 1.0)
    bg.inputs["Strength"].default_value = 0.08

bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
table_surface = bpy.context.active_object
table_surface.name = "Table_Surface"
set_material(table_surface, mat_table)

bpy.ops.mesh.primitive_plane_add(
    size=40.0, location=(0.0, 4.2, 4.0), rotation=(math.pi / 2.0, 0.0, 0.0)
)
back_wall = bpy.context.active_object
back_wall.name = "Back_Wall"
set_material(back_wall, mat_wall)

jug_body = add_uv_sphere(
    "Jug_Body", (-1.62, 0.55, 0.82), (0.82, 0.62, 0.88), mat_jug
)
jug_neck = add_cone(
    "Jug_Neck", (-1.62, 0.55, 1.94), 0.30, 0.24, 0.70, mat_jug
)
jug_lip = add_torus(
    "Jug_Lip", (-1.62, 0.55, 2.29), 0.24, 0.035, mat_jug_rim
)
jug_mouth = add_cylinder(
    "Jug_Mouth_Dark", (-1.62, 0.55, 2.285), 0.19, 0.02, mat_mouth_dark, vertices=32
)
jug_handle = add_torus(
    "Jug_Handle", (-1.88, 0.55, 1.48), 0.32, 0.07, mat_jug,
    rotation=(math.pi / 2.0, 0.0, 0.0), scale=(1.0, 1.18, 1.0)
)

plate = add_cylinder(
    "White_Plate", (-1.05, -0.72, 0.045), 0.95, 0.09, mat_plate,
    vertices=96, scale=(1.0, 0.72, 1.0)
)
plate_rim = add_torus(
    "Plate_Rim", (-1.05, -0.72, 0.09), 0.87, 0.03, mat_plate,
    scale=(1.0, 0.72, 1.0)
)

apple_on_plate = add_uv_sphere(
    "Apple_On_Plate", (-1.32, -0.78, 0.46), (0.37, 0.34, 0.38), mat_apple_green
)

plate_pear = add_pear_mesh(
    "Pear_On_Plate", (-0.45, -0.74, 0.33), 0.30, 0.75, mat_pear_green,
    rotation=(0.0, math.radians(80.0), math.radians(-25.0))
)

center_pear = add_pear_mesh(
    "Large_Center_Pear", (0.48, 0.15, 0.70), 0.52, 1.18, mat_pear_center,
    rotation=(0.0, 0.0, 0.0)
)

right_pear = add_pear_mesh(
    "Right_Pear", (1.55, 0.10, 0.75), 0.52, 1.20, mat_right_pear,
    rotation=(0.0, math.radians(-26.0), math.radians(6.0))
)

small_front_apple = add_uv_sphere(
    "Small_Front_Apple", (0.55, -1.70, 0.34), (0.35, 0.34, 0.35), mat_apple_green
)

large_right_apple = add_uv_sphere(
    "Large_Right_Apple", (1.65, -1.15, 0.48), (0.62, 0.58, 0.55), mat_apple_light_green
)

add_stem_direction("Stem_Plate_Apple", (-1.32, -0.78, 0.84), 0.14, 0.022, (0.05, 0.0, 1.0), mat_stem)

plate_pear_top_local = Vector((0.0, 0.0, 0.36))
plate_pear_rot = plate_pear.rotation_euler.to_matrix()
plate_pear_base = Vector(plate_pear.location) + plate_pear_rot @ plate_pear_top_local
plate_pear_dir = plate_pear_rot @ Vector((0.0, 0.0, 1.0))
add_stem_direction("Stem_Plate_Pear", plate_pear_base, 0.16, 0.022, plate_pear_dir, mat_stem)

center_pear_top_local = Vector((0.0, 0.0, 0.59))
center_pear_rot = center_pear.rotation_euler.to_matrix()
center_pear_base = Vector(center_pear.location) + center_pear_rot @ center_pear_top_local
center_pear_dir = center_pear_rot @ Vector((0.0, 0.0, 1.0))
add_stem_direction("Stem_Center_Pear", center_pear_base, 0.25, 0.032, center_pear_dir, mat_stem)

right_pear_top_local = Vector((0.0, 0.0, 0.60))
right_pear_rot = right_pear.rotation_euler.to_matrix()
right_pear_base = Vector(right_pear.location) + right_pear_rot @ right_pear_top_local
right_pear_dir = right_pear_rot @ Vector((0.0, 0.0, 1.0))
add_stem_direction("Stem_Right_Pear", right_pear_base, 0.32, 0.028, right_pear_dir, mat_stem)

add_stem_direction("Stem_Small_Front_Apple", (0.55, -1.70, 0.69), 0.12, 0.021, (0.0, 0.0, 1.0), mat_stem)
add_stem_direction("Stem_Large_Right_Apple", (1.65, -1.15, 1.03), 0.10, 0.020, (-0.1, 0.0, 1.0), mat_stem)

add_area_light("Key_Light", (-5.0, -6.0, 7.0), 1500.0, 5.0, (-0.2, 0.2, 0.8), (1.0, 0.93, 0.84))
add_area_light("Fill_Light", (4.0, -3.0, 4.0), 60.0, 6.0, (0.0, 0.0, 1.0), (0.65, 0.78, 1.0))
add_area_light("Rim_Light", (2.0, 4.5, 5.0), 35.0, 4.0, (0.0, 0.5, 1.2), (1.0, 0.95, 0.85))

camera_data = bpy.data.cameras.new("ReferenceCamera")
camera = bpy.data.objects.new("ReferenceCamera", camera_data)
bpy.context.collection.objects.link(camera)

camera.location = (-0.2, -9.2, 2.60)
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 3.68
look_at(camera, (-0.1, 0.1, 0.95))

scene.camera = camera
