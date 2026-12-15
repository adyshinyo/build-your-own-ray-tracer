"""Ray tracer dari nol, Python murni tanpa library grafis.

Idenya sederhana: untuk tiap piksel, tembakkan satu sinar dari kamera
ke dunia. Sinar yang menabrak bola/lantai diwarnai dari cahaya yang
sampai ke titik tabrakan (diffuse + specular), dicek bayangannya,
dan kalau permukaannya memantulkan, sinar pantulnya ditelusuri lagi.
Sinar yang lolos jadi langit gradasi.
"""

import math
import struct
import zlib
from collections import namedtuple

Hit = namedtuple("Hit", "t point normal material")


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def mul(a, b):
    return (a[0] * b[0], a[1] * b[1], a[2] * b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def normalize(a):
    length = math.sqrt(dot(a, a)) or 1.0
    return scale(a, 1.0 / length)


def reflect(direction, normal):
    return sub(direction, scale(normal, 2.0 * dot(direction, normal)))


class Ray:
    def __init__(self, origin, direction):
        self.origin = origin
        self.direction = normalize(direction)

    def at(self, t):
        return add(self.origin, scale(self.direction, t))


class Material:
    def __init__(self, color, reflectivity=0.0, specular=0.4, shininess=32):
        self.color = color
        self.reflectivity = reflectivity
        self.specular = specular
        self.shininess = shininess


class Sphere:
    def __init__(self, center, radius, material):
        self.center = center
        self.radius = radius
        self.material = material

    def intersect(self, ray):
        oc = sub(ray.origin, self.center)
        b = dot(oc, ray.direction)
        c = dot(oc, oc) - self.radius ** 2
        discriminant = b * b - c
        if discriminant < 0:
            return None
        root = math.sqrt(discriminant)
        for t in (-b - root, -b + root):
            if t > 1e-4:
                point = ray.at(t)
                normal = normalize(sub(point, self.center))
                return Hit(t, point, normal, self.material)
        return None


class Plane:
    """Lantai horizontal y = height, corak papan catur dua warna."""

    def __init__(self, height, material, checker=None):
        self.height = height
        self.material = material
        self.checker = checker

    def intersect(self, ray):
        if abs(ray.direction[1]) < 1e-8:
            return None
        t = (self.height - ray.origin[1]) / ray.direction[1]
        if t <= 1e-4:
            return None
        point = ray.at(t)
        material = self.material
        if self.checker is not None:
            square = int(math.floor(point[0])) + int(math.floor(point[2]))
            if square % 2:
                material = self.checker
        return Hit(t, point, (0.0, 1.0, 0.0), material)


class Light:
    def __init__(self, position, color=(1.0, 1.0, 1.0), intensity=1.0):
        self.position = position
        self.color = color
        self.intensity = intensity


class Scene:
    def __init__(self, objects, lights, ambient=0.12):
        self.objects = objects
        self.lights = lights
        self.ambient = ambient

    def nearest(self, ray):
        best = None
        for obj in self.objects:
            hit = obj.intersect(ray)
            if hit is not None and (best is None or hit.t < best.t):
                best = hit
        return best


def _sky(direction):
    # Gradasi mega mendung: biru tua di atas, tosca pucat di cakrawala.
    t = 0.5 * (direction[1] + 1.0)
    top = (0.05, 0.16, 0.38)
    horizon = (0.55, 0.78, 0.82)
    return tuple(horizon[i] + t * (top[i] - horizon[i]) for i in range(3))


def trace(ray, scene, depth=3):
    hit = scene.nearest(ray)
    if hit is None:
        return _sky(ray.direction)

    material = hit.material
    color = scale(material.color, scene.ambient)
    view = scale(ray.direction, -1.0)

    for light in scene.lights:
        to_light = sub(light.position, hit.point)
        distance = math.sqrt(dot(to_light, to_light))
        light_dir = scale(to_light, 1.0 / distance)

        # Bayangan: ada benda lain di antara titik ini dan lampu?
        shadow_ray = Ray(add(hit.point, scale(hit.normal, 1e-4)), light_dir)
        blocker = scene.nearest(shadow_ray)
        if blocker is not None and blocker.t < distance:
            continue

        diffuse = max(0.0, dot(hit.normal, light_dir)) * light.intensity
        color = add(color, scale(mul(material.color, light.color), diffuse))

        half = normalize(add(light_dir, view))
        spec = max(0.0, dot(hit.normal, half)) ** material.shininess
        color = add(color, scale(light.color,
                                 spec * material.specular * light.intensity))

    if material.reflectivity > 0 and depth > 0:
        reflected = Ray(add(hit.point, scale(hit.normal, 1e-4)),
                        reflect(ray.direction, hit.normal))
        mirror = trace(reflected, scene, depth - 1)
        color = add(scale(color, 1.0 - material.reflectivity),
                    scale(mirror, material.reflectivity))

    return color


def render(scene, width, height, camera=(0.0, 0.4, 0.0), fov=1.0):
    aspect = width / height
    rows = []
    for y in range(height):
        row = []
        v = (1.0 - 2.0 * (y + 0.5) / height) * fov
        for x in range(width):
            u = (2.0 * (x + 0.5) / width - 1.0) * aspect * fov
            color = trace(Ray(camera, (u, v, -1.0)), scene)
            row.append(tuple(int(255 * min(1.0, max(0.0, c)) ** 0.85)
                             for c in color))
        rows.append(row)
    return rows


def write_png(path, pixels):
    """Tulis PNG RGB 8-bit pakai zlib bawaan, tanpa Pillow."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(
        b"\x00" + b"".join(bytes(px) for px in row) for row in pixels
    )

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def default_scene():
    """Bola-bola warna mega mendung di atas lantai catur biru."""
    navy = Material((0.04, 0.14, 0.36), reflectivity=0.25)
    teal = Material((0.05, 0.45, 0.52), reflectivity=0.15)
    gold = Material((0.85, 0.62, 0.15), reflectivity=0.45, specular=0.8)
    maroon = Material((0.45, 0.08, 0.12), reflectivity=0.2)
    mirror = Material((0.9, 0.92, 0.95), reflectivity=0.85, specular=0.9)
    floor_a = Material((0.75, 0.80, 0.85), reflectivity=0.08)
    floor_b = Material((0.10, 0.25, 0.48), reflectivity=0.08)
    return Scene(
        [
            Sphere((-1.6, 0.0, -5.0), 1.0, navy),
            Sphere((0.0, 0.25, -6.0), 1.25, mirror),
            Sphere((1.7, -0.1, -5.0), 0.9, gold),
            Sphere((-0.7, -0.55, -3.6), 0.45, maroon),
            Sphere((0.85, -0.6, -3.8), 0.4, teal),
            Plane(-1.0, floor_a, checker=floor_b),
        ],
        [Light((-4.0, 5.0, -2.0), intensity=1.1),
         Light((4.0, 3.0, -1.0), color=(1.0, 0.9, 0.75), intensity=0.5)],
    )
