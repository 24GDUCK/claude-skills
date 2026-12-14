"""python test_face.py <ภาพที่มีหน้าคน> : หน้าอยู่ในเฟรมต้องผ่าน ครอปพ้นหน้าต้องไม่ผ่าน"""
import sys
import face
im = face.frames(sys.argv[1])[0]
x, y, w, h = face.pick(face.faces(im))
real = face.frames
face.frames = lambda *a, **k: [im]
assert face.visible('', 0, below=1.0, min_w=0.05) == 1
assert face.visible('', 0, below=y / im.shape[0]) == 0
face.frames = lambda *a, **k: [im[int(y + h * 1.3):]]
assert face.visible('', 0, below=1.0) == 0
print('ok')
