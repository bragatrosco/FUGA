"""Apply a validated indexed MPFB displacement to another compatible character."""

import bpy
import numpy as np


def read_key(key, shape):
    coords = np.empty(shape, dtype=np.float32)
    key.data.foreach_get("co", coords.ravel())
    return coords


def transfer(target, source, operation, arguments, asymmetry):
    duplicate = source.copy()
    mesh = source.data.copy()
    duplicate.data = mesh
    bpy.context.scene.collection.objects.link(duplicate)
    result = None
    try:
        for name in ("FUGA_V067_Visualizacao_Temporaria", "FUGA_V067_Assimetria_Anatomica"):
            key = mesh.shape_keys.key_blocks.get(name)
            if key is not None:
                key.value = 0.0
        bpy.context.view_layer.update()
        if asymmetry:
            result = operation(duplicate, **arguments)
            if not result.get("confirmada"):
                return result
            key = mesh.shape_keys.key_blocks["FUGA_V067_Assimetria_Anatomica"]
            shape = (len(mesh.vertices), 3)
            delta = read_key(key, shape) - read_key(key.relative_key, shape)
        else:
            neutral = operation(duplicate)["coordenadas"].copy()
            result = operation(duplicate, **arguments)
            delta = result["coordenadas"] - neutral
    finally:
        bpy.data.objects.remove(duplicate, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        bpy.context.view_layer.update()

    keys = target.data.shape_keys
    name = "FUGA_V067_Assimetria_Transferida" if asymmetry else "FUGA_V067_Anatomia_Transferida"
    basis = read_key(keys.reference_key, delta.shape)
    proposed = np.asarray(basis + delta, dtype=np.float32)
    if not np.isfinite(proposed).all():
        raise ValueError("Coordenadas inválidas no personagem selecionado")
    target.data.calc_loop_triangles()
    triangles = np.empty(len(target.data.loop_triangles) * 3, dtype=np.int32)
    target.data.loop_triangles.foreach_get("vertices", triangles)
    triangles = triangles.reshape(-1, 3)
    changed = np.any(delta != 0.0, axis=1)
    affected = triangles[changed[triangles].any(axis=1)]
    before, after = basis[affected], proposed[affected]
    original_normals = np.cross(before[:, 1] - before[:, 0], before[:, 2] - before[:, 0])
    changed_normals = np.cross(after[:, 1] - after[:, 0], after[:, 2] - after[:, 0])
    original_size = np.linalg.norm(original_normals, axis=1)
    valid = original_size > 1e-9
    if np.any(np.sum(original_normals[valid] * changed_normals[valid], axis=1) <= 0):
        raise ValueError("A deformação inverteria faces no personagem selecionado")

    key = keys.key_blocks.get(name)
    if not changed.any() and key is None:
        return result
    if key is not None and any(other != key and other.relative_key == key for other in keys.key_blocks):
        raise ValueError("Outra shape key depende da deformação transferida")
    created = key is None
    if created:
        key = target.shape_key_add(name=name, from_mix=False)
    saved = (read_key(key, basis.shape), key.value, key.relative_key, key.mute)
    try:
        key.relative_key = keys.reference_key
        key.mute = False
        key.data.foreach_set("co", proposed.ravel())
        key.value = float(changed.any())
        target.data.update()
        bpy.context.view_layer.update()
    except Exception:
        if created:
            target.shape_key_remove(key)
        else:
            coords, key.value, key.relative_key, key.mute = saved
            key.data.foreach_set("co", coords.ravel())
        bpy.context.view_layer.update()
        raise
    return result
