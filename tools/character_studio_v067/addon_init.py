"""FUGA Character Studio V0.6.7 recovery candidate."""

bl_info = {
    "name": "FUGA Character Studio V0.6.7 - Recuperacao",
    "version": (0, 6, 7),
    "blender": (5, 2, 0),
    "location": "View3D > Sidebar > FUGA",
    "description": "Exibe o estado da recuperacao estrutural do FUGA",
    "category": "3D View",
}

import bpy
import json
from pathlib import Path
from . import painel_anatomia


_REPORT = Path(__file__).with_name("validation_integracao_privada.json")
_INTEGRATED = _REPORT.is_file() and json.loads(
    _REPORT.read_text(encoding="utf-8")
)["aprovada"]
_MOTOR = Path(__file__).with_name("validation_motor_isolado.json")
_PREVIEW = json.loads(_MOTOR.read_text(encoding="utf-8"))["previa_visual"] if _MOTOR.is_file() else None
_preview_handler = None
_projection = "0.1"
_live = None
_live_result = None
_history = {}
_history_items = []
_history_base = None
_history_selected = None
_lab = None
_lab_edges = None
_viewport_3d = False
_legacy = None


def attach_legacy(key, visualize, transaction=None, asymmetry=None):
    global _legacy
    _legacy = (key.id_data.as_pointer(), key.as_pointer(), visualize)
    if transaction is not None:
        painel_anatomia.bind(transaction, legacy_key, set_preview, asymmetry)


def legacy_key(context):
    if _legacy is None or context.scene is None:
        return None
    lab = context.scene.objects.get("FUGA_Human_Laboratorio_V067")
    if lab is None or lab.type != "MESH" or lab.data.shape_keys is None:
        return None
    if lab.data.shape_keys.as_pointer() != _legacy[0]:
        return None
    key = lab.data.shape_keys.key_blocks.get("FUGA_V067_Visualizacao_Temporaria")
    return key if key is not None and key.as_pointer() == _legacy[1] else None


def attach_lab(scene, historical_base):
    import numpy as np

    global _lab, _lab_edges
    lab = scene.objects.get("FUGA_Human_Laboratorio_V067")
    if lab is None or lab.type != "MESH" or len(lab.data.vertices) != len(historical_base):
        return None
    keys = lab.data.shape_keys
    if keys is None or not keys.use_relative:
        return None

    def coordinates(key):
        output = np.empty(historical_base.shape, dtype=np.float32)
        key.data.foreach_get("co", output.ravel())
        return output.astype(np.float64)

    reference = keys.reference_key
    neutral = coordinates(reference)
    for key in keys.key_blocks:
        if key == reference or not key.value or key.mute or key.name.startswith("FUGA_V067_"):
            continue
        if key.vertex_group:
            return None
        neutral += key.value * (coordinates(key) - coordinates(key.relative_key))
    error = float(np.linalg.norm(neutral - historical_base, axis=1).max())
    if error >= 1e-6:
        return None
    edges = np.empty((len(lab.data.edges), 2), dtype=np.int32)
    lab.data.edges.foreach_get("vertices", edges.ravel())
    _lab = lab
    _lab_edges = edges
    return error


def attach_history(base, configurations):
    import numpy as np

    global _history, _history_items, _history_base
    if (base.shape != (19158, 3) or len(configurations) != 33
            or not np.isfinite(base).all()
            or not all(target.shape == base.shape and np.isfinite(target).all()
                       for target in configurations.values())):
        raise ValueError("Catálogo histórico incompleto")
    _history_base, _history = base, configurations
    _history_items = [(name, name.replace("_", " "), "") for name in configurations]


def history_items(self, context):
    return _history_items


def attach_live_calculator(operation, base):
    import numpy as np

    if base.ndim != 2 or base.shape[1] != 3 or not np.isfinite(base).all():
        raise ValueError("Base de projeção inválida")
    _bind_live(operation, base, np)


def _bind_live(operation, base, np):
    global _live

    def calculate(value):
        response = operation(base, projecao=value)
        coordinates = response.get("coordenadas")
        if (not response.get("segura") or not isinstance(coordinates, np.ndarray)
                or coordinates.shape != base.shape or not np.isfinite(coordinates).all()):
            raise ValueError(f"Projeção rejeitada pelo motor ({response.get('status', 'sem status')})")
        changed = np.any(coordinates != base, axis=1)
        return base[changed].tolist(), coordinates[changed].tolist()

    _live = calculate


def preview_points(width, height, projection=None):
    if projection is None and _live_result is not None:
        base, result = _live_result
        if not base:
            base = result = _PREVIEW["base"]
        return project_points(width, height, base, result, (result,))
    base = _PREVIEW["base"]
    samples = _PREVIEW["amostras"]
    result = samples[_projection if projection is None else projection]
    return project_points(width, height, base, result, samples.values())


def project_points(width, height, base, result, samples):
    points = base + [point for sample in samples for point in sample]
    horizontal = max(range(3), key=lambda axis: sum(
        (after[axis] - before[axis]) ** 2
        for sample in samples for before, after in zip(base, sample)
    ))
    vertical = max((axis for axis in range(3) if axis != horizontal), key=lambda axis:
                   max(p[axis] for p in points) - min(p[axis] for p in points))
    left, right = min(p[horizontal] for p in points), max(p[horizontal] for p in points)
    bottom, top = min(p[vertical] for p in points), max(p[vertical] for p in points)
    scale = min(width * 0.6 / max(right - left, 1e-8),
                height * 0.6 / max(top - bottom, 1e-8))

    def project(coords):
        return [((p[horizontal] - (left + right) / 2) * scale + width / 2,
                 (p[vertical] - (bottom + top) / 2) * scale + height / 2, 0.0) for p in coords]

    return project(base), project(result)


def draw_preview():
    import gpu
    from gpu_extras.batch import batch_for_shader

    region = bpy.context.region
    if region is None or region.type != "WINDOW":
        return
    base, result = preview_points(region.width, region.height)
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    shader.bind()
    try:
        for points, color, size in ((base, (0.65, 0.72, 0.82, 1.0), 7.0),
                                    (result, (1.0, 0.53, 0.16, 1.0), 3.0)):
            gpu.state.point_size_set(size)
            shader.uniform_float("color", color)
            batch_for_shader(shader, "POINTS", {"pos": points}).draw(shader)
    finally:
        gpu.state.point_size_set(1.0)


def preview_points_3d():
    from mathutils import Vector

    base, result = (_live_result if _live_result is not None else
                    (_PREVIEW["base"], _PREVIEW["amostras"][_projection]))
    matrix = _lab.matrix_world
    return tuple([tuple(matrix @ Vector(point)) for point in coords]
                 for coords in (base, result))


def preview_wireframe_3d():
    import numpy as np
    from mathutils import Vector

    target = _history[_history_selected]
    changed = np.any(target != _history_base, axis=1)
    edges = _lab_edges[changed[_lab_edges].any(axis=1)]
    matrix = _lab.matrix_world
    return [tuple(matrix @ Vector(target[index])) for index in edges.ravel()]


def draw_preview_3d():
    import gpu
    from gpu_extras.batch import batch_for_shader

    if not _history_selected or bpy.context.scene.objects.get(_lab.name) != _lab:
        return
    base, result = preview_points_3d()
    if not base:
        return
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    shader.bind()
    wireframe = preview_wireframe_3d()
    if wireframe:
        shader.uniform_float("color", (0.28, 0.72, 0.92, 1.0))
        batch_for_shader(shader, "LINES", {"pos": wireframe}).draw(shader)
    shader.uniform_float("color", (1.0, 0.53, 0.16, 1.0))
    batch_for_shader(shader, "LINES", {"pos": [point for pair in zip(base, result) for point in pair]}).draw(shader)
    try:
        gpu.state.point_size_set(5.0)
        batch_for_shader(shader, "POINTS", {"pos": result}).draw(shader)
    finally:
        gpu.state.point_size_set(1.0)


def set_preview(visible):
    global _preview_handler
    if visible and _preview_handler is None:
        _preview_handler = bpy.types.SpaceView3D.draw_handler_add(
            draw_preview_3d if _viewport_3d else draw_preview, (), "WINDOW",
            "POST_VIEW" if _viewport_3d else "POST_PIXEL",
        )
    elif not visible and _preview_handler is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_preview_handler, "WINDOW")
        _preview_handler = None
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def leave_3d():
    global _viewport_3d
    if _viewport_3d:
        set_preview(False)
        _viewport_3d = False


class FUGA_OT_preview(bpy.types.Operator):
    bl_idname = "fuga.preview_recovery"
    bl_label = "Prévia de projeção"
    projection: bpy.props.StringProperty()

    @classmethod
    def poll(cls, context):
        return _PREVIEW is not None and context.area is not None and context.area.type == "VIEW_3D"

    def execute(self, context):
        global _projection, _live_result, _history_selected
        if self.projection:
            if self.projection not in _PREVIEW["amostras"]:
                self.report({"ERROR"}, "Amostra de projeção indisponível")
                return {"CANCELLED"}
            _projection = self.projection
            _live_result = None
            _history_selected = None
            leave_3d()
            set_preview(True)
            return {"FINISHED"}
        set_preview(_preview_handler is None)
        return {"FINISHED"}


class FUGA_OT_live_projection(bpy.types.Operator):
    bl_idname = "fuga.live_projection"
    bl_label = "Calcular projeção"
    value: bpy.props.FloatProperty(name="Projeção", min=-0.2, max=0.2, precision=3)

    @classmethod
    def poll(cls, context):
        return _live is not None and FUGA_OT_preview.poll(context)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        global _live_result, _history_selected
        try:
            _live_result = _live(self.value)
        except (ValueError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        _history_selected = None
        leave_3d()
        set_preview(True)
        return {"FINISHED"}


class FUGA_OT_historical_preview(bpy.types.Operator):
    bl_idname = "fuga.historical_preview"
    bl_label = "Configurações históricas"
    bl_property = "configuration"
    configuration: bpy.props.EnumProperty(name="Configuração", items=history_items)

    @classmethod
    def poll(cls, context):
        return bool(_history) and FUGA_OT_preview.poll(context)

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        import numpy as np

        global _live_result, _history_selected
        target = _history[self.configuration]
        changed = np.any(target != _history_base, axis=1)
        if changed.any():
            _live_result = _history_base[changed].tolist(), target[changed].tolist()
        else:
            reference = _history_base[::16].tolist()
            _live_result = reference, reference
        _history_selected = self.configuration
        set_preview(True)
        return {"FINISHED"}


class FUGA_OT_toggle_preview_space(bpy.types.Operator):
    bl_idname = "fuga.toggle_preview_space"
    bl_label = "Alternar prévia 3D"

    @classmethod
    def poll(cls, context):
        return _lab is not None and _history_selected is not None and FUGA_OT_preview.poll(context)

    def execute(self, context):
        global _viewport_3d
        set_preview(False)
        _viewport_3d = not _viewport_3d
        set_preview(True)
        return {"FINISHED"}


class FUGA_OT_apply_history(bpy.types.Operator):
    bl_idname = "fuga.apply_history"
    bl_label = "Aplicar configuração"
    reset: bpy.props.BoolProperty(default=False)

    @classmethod
    def poll(cls, context):
        return legacy_key(context) is not None

    def execute(self, context):
        key = legacy_key(context)
        name = "REFERENCIA" if self.reset else _history_selected
        if name is None:
            self.report({"ERROR"}, "Escolha uma configuração histórica")
            return {"CANCELLED"}
        try:
            _legacy[2](name)
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if self.reset:
            key.value = 0.0
            context.view_layer.update()
        set_preview(False)
        return {"FINISHED"}


class FUGA_PT_recovery(bpy.types.Panel):
    bl_label = "FUGA Character Studio V0.6.7"
    bl_idname = "FUGA_PT_recovery"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "FUGA"

    def draw(self, context):
        if _INTEGRATED:
            self.layout.label(text="A3, Namespace e caches validados")
            self.layout.label(text="Visualização histórica restaurada" if legacy_key(context) else
                              "Visualização histórica sem vínculo com a cena" if _legacy else
                              "Visualizacao historica protegida")
            if _PREVIEW:
                if _live is not None:
                    self.layout.operator("fuga.live_projection")
                if _history:
                    self.layout.operator("fuga.historical_preview")
                if _legacy is not None:
                    if _history_selected is not None:
                        self.layout.operator("fuga.apply_history")
                    self.layout.operator("fuga.apply_history", text="Restaurar referência neutra").reset = True
                if _lab is not None and _history_selected is not None:
                    self.layout.operator("fuga.toggle_preview_space",
                                         text="Mostrar gráfico 2D" if _viewport_3d else "Mostrar no personagem")
                self.layout.operator("fuga.preview_recovery",
                                     text="Ocultar amostra" if _preview_handler else "Ver amostra de projeção")
                if _preview_handler:
                    if _history_selected:
                        self.layout.label(text=_history_selected.replace("_", " ").title())
                    self.layout.label(text="Projeção")
                    row = self.layout.row(align=True)
                    for value in _PREVIEW["amostras"]:
                        button = row.operator("fuga.preview_recovery",
                                              text=value.replace(".", ","),
                                              depress=value == _projection and _live_result is None)
                        button.projection = value
                    self.layout.label(text="Azul: arestas • Laranja: deslocamentos" if _viewport_3d else
                                           "Cinza: base • Laranja: resultado")
        else:
            self.layout.label(text="Validacao estrutural offline concluida")
            self.layout.label(text="Integracao real A3/Namespace pendente")


def register():
    bpy.utils.register_class(FUGA_OT_preview)
    bpy.utils.register_class(FUGA_OT_live_projection)
    bpy.utils.register_class(FUGA_OT_historical_preview)
    bpy.utils.register_class(FUGA_OT_toggle_preview_space)
    bpy.utils.register_class(FUGA_OT_apply_history)
    bpy.utils.register_class(FUGA_PT_recovery)
    painel_anatomia.register()


def unregister():
    global _live, _live_result, _history, _history_items, _history_base, _history_selected
    global _lab, _lab_edges, _viewport_3d, _legacy
    set_preview(False)
    _live = _live_result = None
    _history, _history_items, _history_base, _history_selected = {}, [], None, None
    _lab, _lab_edges, _viewport_3d = None, None, False
    _legacy = None
    painel_anatomia.unregister()
    bpy.utils.unregister_class(FUGA_PT_recovery)
    bpy.utils.unregister_class(FUGA_OT_live_projection)
    bpy.utils.unregister_class(FUGA_OT_historical_preview)
    bpy.utils.unregister_class(FUGA_OT_toggle_preview_space)
    bpy.utils.unregister_class(FUGA_OT_apply_history)
    bpy.utils.unregister_class(FUGA_OT_preview)
