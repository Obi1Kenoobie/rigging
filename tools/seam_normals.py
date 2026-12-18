"""Seam Normals: make the vertex normals continuous across the seam between two meshes.

Select the seam edges (or vertices) of both meshes, e.g. the neck border of the head and
the body, and run. Each seam vertex gets the average of its own normal and the other
mesh's normal at the same spot, so both sides end up with the same normal and the seam
shades as one surface. This is the selection-based version of the seam normal fix that
metahuman_exporter applies on export (match_seam_normals).

- The two seams don't need the same vertex count: the other mesh's normal is sampled on
  its closest selected seam edge, blending the normals of the edge's two end vertices.
- Skinned / deformed meshes are written in their Orig shape (bind pose), the way the
  exporter pushes its result, so the skinning is kept and no history is added.
- The new normals are locked (user normals), as they are after the exporter's fix.

Usage:
    from rigging.tools import seam_normals
    seam_normals.run()
"""
import maya.cmds as cmds
import maya.api.OpenMaya as om


# Seam vertices further than this from the other mesh's seam are left alone (scene units)
MAX_DISTANCE = 1.0


def run(max_distance=MAX_DISTANCE):
    """Average the normals across the seam of the two meshes whose edges are selected."""
    try:
        count = match_selected_seam_normals(max_distance=max_distance)
    except RuntimeError as e:
        cmds.warning(str(e))
        return 0
    cmds.inViewMessage(amg='Seam normals averaged on <hl>{}</hl> vertices'.format(count),
                       pos='topCenter', fade=True)
    return count


def match_selected_seam_normals(max_distance=MAX_DISTANCE):
    """Average the seam normals from the current component selection. Returns the vertex count changed."""
    selection = _selected_vertices()
    if len(selection) != 2:
        raise RuntimeError("Select the seam edges of exactly two meshes (found {}).".format(len(selection)))
    (mesh_a, verts_a), (mesh_b, verts_b) = selection.items()
    return match_seam_normals(mesh_a, verts_a, mesh_b, verts_b, max_distance=max_distance)


def match_seam_normals(mesh_a, verts_a, mesh_b, verts_b, max_distance=MAX_DISTANCE):
    """
    Set the normal of every given seam vertex of both meshes to the average of its own
    normal and the other mesh's normal at the same position.

    Args:
        mesh_a, mesh_b (str): mesh transforms or shapes.
        verts_a, verts_b (list[int]): seam vertex ids on each mesh.
        max_distance (float): verts further than this from the other seam are skipped.

    Returns:
        int: number of vertices whose normal was set.
    """
    seams = [_Seam(mesh_a, verts_a), _Seam(mesh_b, verts_b)]

    # compute everything from the current normals before writing any
    results = []
    skipped = 0
    for own, other in ((seams[0], seams[1]), (seams[1], seams[0])):
        normals = {}
        for v in own.verts:
            sample = other.sample(own.points[v], max_distance)
            if sample is None:
                skipped += 1
                continue
            avg = own.normals[v] + sample
            if avg.length() < 1e-8:  # opposite normals, nothing sensible to average
                skipped += 1
                continue
            normals[v] = avg.normal()
        results.append((own, normals))

    if skipped:
        cmds.warning("{} seam vertices had no counterpart within {} on the other mesh and were left "
                     "unchanged.".format(skipped, max_distance))

    cmds.undoInfo(openChunk=True, chunkName='seam_normals')
    try:
        for seam, normals in results:
            seam.write(normals)
    finally:
        cmds.undoInfo(closeChunk=True)
    return sum(len(n) for _, n in results)


class _Seam(object):
    """Bind pose world positions / normals of one mesh's seam vertices, and its seam edges."""

    def __init__(self, mesh, verts):
        self.mesh = mesh
        self.shape = _write_shape(mesh)
        self.verts = sorted(set(verts))

        dag = _dagpath(self.shape)
        fn = om.MFnMesh(dag)
        self.matrix = dag.inclusiveMatrix()
        self.points = {v: om.MVector(fn.getPoint(v, om.MSpace.kWorld)) for v in self.verts}
        self.normals = {v: vertex_normal(dag, v) for v in self.verts}

        # seam edges: mesh edges with both ends in the selection
        vert_set = set(self.verts)
        self.edges = []
        it = om.MItMeshEdge(dag)
        while not it.isDone():
            a, b = it.vertexId(0), it.vertexId(1)
            if a in vert_set and b in vert_set:
                self.edges.append((a, b))
            it.next()

    def sample(self, point, max_distance):
        """This seam's normal at the closest seam point to `point`, or None if too far."""
        best = None
        for a, b in self.edges:
            pa, pb = self.points[a], self.points[b]
            ab = pb - pa
            length_sq = ab * ab
            t = 0.0 if length_sq < 1e-12 else max(0.0, min(1.0, ((point - pa) * ab) / length_sq))
            dist = (pa + ab * t - point).length()
            if best is None or dist < best[0]:
                best = (dist, a, b, t)
        # no seam edges (single vertices selected): closest vertex
        for v in self.verts if not self.edges else ():
            dist = (self.points[v] - point).length()
            if best is None or dist < best[0]:
                best = (dist, v, v, 0.0)

        if best is None or best[0] > max_distance:
            return None
        _, a, b, t = best
        return (self.normals[a] * (1.0 - t) + self.normals[b] * t).normal()

    def write(self, normals):
        """Set and lock the given {vertex id: world normal} on the write shape (Orig if deformed)."""
        if not normals:
            return
        # world -> object space for normals: transpose of the object -> world matrix
        to_object = self.matrix.transpose()

        history = cmds.constructionHistory(query=True, toggle=True)
        cmds.constructionHistory(toggle=False)
        try:
            for v, n in normals.items():
                n = (n * to_object).normal()
                cmds.polyNormalPerVertex('{}.vtx[{}]'.format(self.shape, v), xyz=(n.x, n.y, n.z))
        finally:
            cmds.constructionHistory(toggle=history)


def vertex_normal(dag, vertex):
    """
    World space normal of a vertex as it shades: the average of its face-vertex normals.
    Unlike MFnMesh.getVertexNormal, this keeps user (locked) normals.
    """
    it = om.MItMeshVertex(dag)
    it.setIndex(vertex)
    total = om.MVector()
    for n in it.getNormals(om.MSpace.kWorld):
        total += om.MVector(n)
    return total.normal()


def _selected_vertices():
    """{mesh transform: [vertex ids]} from the selected edges / vertices / faces, in selection order."""
    sel = cmds.ls(orderedSelection=True) or cmds.ls(selection=True)
    result = {}
    for comp in sel:
        if '.' not in comp:
            continue
        node = comp.split('.', 1)[0]
        if cmds.nodeType(node) == 'mesh':
            node = cmds.listRelatives(node, parent=True, fullPath=True)[0]
        node = cmds.ls(node, long=True)[0]
        verts = cmds.ls(cmds.polyListComponentConversion(comp, toVertex=True), flatten=True)
        ids = [int(v.rsplit('[', 1)[1].rstrip(']')) for v in verts]
        result.setdefault(node, []).extend(ids)
    return result


def _write_shape(mesh):
    """The shape whose normals should change: the Orig shape if the mesh is deformed, else its shape."""
    if cmds.nodeType(mesh) == 'mesh':
        shape = cmds.ls(mesh, long=True)[0]
    else:
        shapes = cmds.listRelatives(mesh, shapes=True, noIntermediate=True, type='mesh', fullPath=True) or []
        if not shapes:
            raise RuntimeError("No mesh shape found on: {}".format(mesh))
        shape = shapes[0]

    # no deformers: write on the visible shape (any modelling history just gets a normal node)
    if not cmds.ls(cmds.listHistory(shape, pruneDagObjects=True) or [], type='geometryFilter'):
        return shape

    result = cmds.deformableShape(shape, originalGeometry=True)
    if isinstance(result, (list, tuple)):
        result = result[0] if result else ''
    if not result:
        raise RuntimeError("Could not find the original (bind pose) shape of '{}'.".format(shape))

    orig = cmds.ls(result.split('.')[0], long=True)[0]
    if cmds.nodeType(orig) != 'mesh' or cmds.listConnections(orig + '.inMesh', source=True, destination=False):
        raise RuntimeError("The original geometry of '{}' is driven by construction history. "
                           "Delete non-deformer history first.".format(shape))
    return orig


def _dagpath(node):
    return om.MSelectionList().add(node).getDagPath(0)
