# Run with Godot 4 --headless --script godot_probe.gd -- MODEL.glb REPORT.json [motion.json]
extends SceneTree

var report = {"host":"Godot", "version":Engine.get_version_info().string,
    "status":"FAIL", "errors":[], "motion":"NOT TESTED", "visual":"NOT TESTED"}
var destination = ""
var nodes = {}
var meshes = []
var players = []

func _initialize():
    call_deferred("start")

func finish(error=""):
    if error != "":
        report.errors.append(error)
    if report.errors.is_empty():
        report.status = "PASS"
    if destination != "":
        var f = FileAccess.open(destination,FileAccess.WRITE)
        if not f:
            printerr("Cannot write report")
            quit(2)
            return
        f.store_string(JSON.stringify(report, "  ") + "\n")
        f.close()
    print(JSON.stringify(report))
    quit(0 if report.status == "PASS" else 1)

func collect(n):
    var key = str(n.name)
    if not nodes.has(key):
        nodes[key] = []
    nodes[key].append(n)
    if n is AnimationPlayer:
        players.append(n)
    if n is MeshInstance3D and n.mesh != null:
        meshes.append(n)
    for c in n.get_children():
        collect(c)

func point(s):
    if not nodes.has(s) or nodes[s].size() != 1 or not nodes[s][0] is Node3D:
        return null
    return nodes[s][0]

# Sum projected triangle areas at the floor. A single tangent point has zero area.
# Use only ordinary closed rigid soles without duplicate or overlapping faces.
func contact(mesh, transform, ground, epsilon):
    var vertices = mesh.get_faces()
    var lowest = INF
    var area = 0.0
    for k in range(0,vertices.size(),3):
        var a = transform * vertices[k]
        var b = transform * vertices[k+1]
        var c = transform * vertices[k+2]
        lowest = min(lowest,a.y,b.y,c.y)
        if max(abs(a.y-ground),abs(b.y-ground),abs(c.y-ground)) <= epsilon:
            area += abs((b-a).cross(c-a).y)*0.5
    return Vector2(abs(lowest-ground),area)

func start():
    var args = OS.get_cmdline_user_args()
    if args.size() < 2 or args.size() > 3:
        finish("Pass GLB, output JSON and optional motion contract")
        return
    destination = args[1]
    var ext = "GLTFDocumentExtensionConvertImporterMesh"
    if ClassDB.can_instantiate(ext):
        GLTFDocument.register_gltf_document_extension(ClassDB.instantiate(ext), true)
    var doc = GLTFDocument.new()
    var state = GLTFState.new()
    var err = doc.append_from_file(args[0],state)
    if err != OK:
        finish("GLB read failed (%s)" % err)
        return
    var scene = doc.generate_scene(state, 60.0, false, false)
    if not scene:
        finish("Scene could not be instantiated")
        return
    root.add_child(scene)
    collect(scene)
    report["instances"] = meshes.size()
    report["placed_triangles"] = 0
    report["clips"] = []
    for p in players:
        for c in p.get_animation_list():
            report.clips.append(str(c))
    if meshes.is_empty():
        finish("No imported meshes")
        return
    for m in meshes:
        if not m.global_transform.is_finite() or not m.get_aabb().is_finite():
            finish("Nonfinite geometry " + str(m.name))
            return
        report.placed_triangles += int(m.mesh.get_faces().size()/3)
    if report.placed_triangles == 0:
        finish("Empty triangle set")
        return
    if args.size() == 3:
        var spec = JSON.parse_string(FileAccess.get_file_as_string(args[2]))
        if not spec is Dictionary or not spec.has("clip") or not spec.has("moving_node"):
            finish("Motion contract requires clip and moving_node")
            return
        report.motion = "FAIL"
        var player
        for p in players:
            if p.has_animation(spec.clip):
                if player != null:
                    finish("Ambiguous animation " + spec.clip)
                    return
                player = p
        if not player:
            finish("Missing clip " + spec.clip)
            return
        var focus = point(spec.moving_node)
        if not focus:
            finish("Missing or ambiguous moving_node")
            return
        var duration = player.get_animation(spec.clip).length
        var fps = int(spec.get("fps",60))
        var contacts = spec.get("planted", [])
        if duration <= 0 or fps <= 0 or duration * fps > 36000:
            finish("Check duration and sample rate (limit 36000 intervals)")
            return
        if abs(duration - float(spec.get("duration_s",duration))) > 0.001:
            finish("Duration outside tolerance")
            return
        for name in contacts:
            var foot = point(name)
            if not foot is MeshInstance3D or foot.skin != null:
                finish("Expected a unique rigid sole mesh " + name)
                return
        var intervals = int(ceil(duration*fps))
        var required_area = float(spec.get("min_support_area_m2",0.0))
        var epsilon = float(spec.get("contact_band_m",.00001))
        if required_area < 0 or epsilon <= 0 or (required_area > 0 and contacts.is_empty()):
            finish("Check support threshold and list of planted meshes")
            return
        var areas = {}
        var cached = {}
        var last_contact_transform = {}
        var initial = {}
        var max_travel = 0.0
        var max_angle = 0.0
        var drift = 0.0
        var ground_error = 0.0
        var closure = 0.0
        var turn = 0.0
        var scale_error = 0.0
        player.play(spec.clip)
        # Include both endpoints for loop checks. Only the first N samples are encoded.
        for i in range(intervals+1):
            player.seek(min(float(i)/fps, duration), true)
            for m in meshes + [focus]:
                var T = m.global_transform
                if not T.is_finite():
                    finish("Nonfinite transform at sample %d" % i)
                    return
                if i == 0:
                    initial[m] = T
                var d = T.origin.distance_to(initial[m].origin)
                var q1 = T.basis.orthonormalized().get_rotation_quaternion()
                var q2 = initial[m].basis.orthonormalized().get_rotation_quaternion()
                var angle = rad_to_deg(q1.angle_to(q2))
                if m == focus:
                    max_travel = max(max_travel,d)
                    max_angle = max(max_angle,angle)
                if contacts.has(str(m.name)):
                    drift = max(drift,d)
                    if not cached.has(m) or last_contact_transform[m] != T:
                        cached[m] = contact(m.mesh,T,spec.get("ground_y_m",0.0),epsilon)
                        last_contact_transform[m] = T
                    ground_error = max(ground_error,cached[m].x)
                    var sole_name = str(m.name)
                    areas[sole_name] = min(areas.get(sole_name,INF),cached[m].y)
                if i == intervals:
                    closure = max(closure,d)
                    turn = max(turn,angle)
                    scale_error = max(scale_error,T.basis.get_scale().distance_to(initial[m].basis.get_scale()))
        report["measurements"] = {"clip":spec.clip,"seconds":duration,"samples":intervals+1,
            "planted":contacts,"max_sole_origin_drift_m":drift,"max_sole_vertex_error_m":ground_error,
            "contact_band_m":epsilon,"min_support_area_m2":areas,
            "moving_node":spec.moving_node,"max_travel_m":max_travel,"max_rotation_deg":max_angle,
            "end_offset_m":closure,"end_angle_deg":turn,"end_scale_error":scale_error}
        var tol = spec.get("tolerance_m",.001)
        for sole in areas:
            if areas[sole] < required_area:
                report.errors.append("Insufficient support area for " + sole)
        if drift > tol or ground_error > tol:
            report.errors.append("Foot contact outside tolerance")
        if max_travel < spec.get("min_travel_m",0) or max_angle < spec.get("min_rotation_deg",0):
            report.errors.append("Motion below contract threshold")
        if max_travel < .00001 and max_angle < .1:
            report.errors.append("Moving node did not move")
        if spec.get("loop",false) and (closure > tol or turn > .1 or scale_error > .001):
            report.errors.append("Open loop")
        if report.errors.is_empty():
            report.motion = "PASS"
    finish()
