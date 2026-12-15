import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ray_tracer import (
    Light, Material, Plane, Ray, Scene, Sphere,
    default_scene, render, trace, write_png,
)


class TestGeometry(unittest.TestCase):
    def test_sphere_hit_and_normal(self):
        s = Sphere((0, 0, -5), 1.0, Material((1, 0, 0)))
        hit = s.intersect(Ray((0, 0, 0), (0, 0, -1)))
        self.assertIsNotNone(hit)
        self.assertAlmostEqual(hit.t, 4.0)
        self.assertEqual(hit.normal, (0.0, 0.0, 1.0))

    def test_sphere_miss(self):
        s = Sphere((0, 0, -5), 1.0, Material((1, 0, 0)))
        self.assertIsNone(s.intersect(Ray((0, 3, 0), (0, 0, -1))))

    def test_plane_hit(self):
        p = Plane(-1.0, Material((0.5, 0.5, 0.5)))
        hit = p.intersect(Ray((0, 0, 0), (0, -1, -1)))
        self.assertIsNotNone(hit)
        self.assertAlmostEqual(hit.point[1], -1.0)
        self.assertEqual(hit.normal, (0.0, 1.0, 0.0))

    def test_nearest_hit_wins(self):
        scene = Scene(
            [Sphere((0, 0, -3), 1.0, Material((1, 0, 0))),
             Sphere((0, 0, -6), 1.0, Material((0, 1, 0)))],
            [Light((5, 5, 0))],
        )
        color = trace(Ray((0, 0, 0), (0, 0, -1)), scene)
        self.assertGreater(color[0], color[1])  # bola merah di depan


class TestShading(unittest.TestCase):
    def test_shadow_darkens(self):
        blocker = Sphere((0, 2, -3), 0.8, Material((0, 0, 1)))
        floor = Plane(-1.0, Material((1, 1, 1)))
        light = Light((0, 5, -3))
        lit = Scene([floor], [light])
        shaded = Scene([floor, blocker], [light])
        ray = Ray((0, 0, 0), (0, -1, -3))
        self.assertLess(sum(trace(ray, shaded)), sum(trace(ray, lit)))

    def test_reflection_mirrors_red_sphere(self):
        mirror = Sphere((0, 0, -5), 1.0,
                        Material((0.1, 0.1, 0.1), reflectivity=0.9))
        red = Sphere((0, 0, 3), 2.0, Material((1, 0, 0)))
        scene = Scene([mirror, red], [Light((2, 1, 0))])
        color = trace(Ray((0, 0, 0), (0, 0, -1)), scene)
        self.assertGreater(color[0], 0.3)
        self.assertGreater(color[0], color[1] * 2)

    def test_specular_highlight(self):
        ball = Sphere((0, 0, -5), 1.0,
                      Material((0.2, 0.2, 0.2), specular=1.0, shininess=50))
        scene = Scene([ball], [Light((0, 0, 5))])
        center = trace(Ray((0, 0, 0), (0, 0, -1)), scene)
        edge = trace(Ray((0, 0, 0), (0.18, 0, -1)), scene)
        self.assertGreater(sum(center), sum(edge))

    def test_sky_gradient_miss(self):
        scene = Scene([], [Light((0, 5, 0))])
        up = trace(Ray((0, 0, 0), (0, 1, -1)), scene)
        down = trace(Ray((0, 0, 0), (0, -0.2, -1)), scene)
        self.assertNotEqual(up, down)


class TestRender(unittest.TestCase):
    def test_render_dimensions_and_variety(self):
        pixels = render(default_scene(), 48, 27)
        self.assertEqual(len(pixels), 27)
        self.assertEqual(len(pixels[0]), 48)
        colors = {px for row in pixels for px in row}
        self.assertGreater(len(colors), 20)

    def test_write_png_header(self):
        path = "/tmp/test-ray.png"
        write_png(path, [[(255, 0, 0), (0, 255, 0)]])
        with open(path, "rb") as f:
            data = f.read()
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertIn(b"IHDR", data)
        self.assertIn(b"IEND", data)


if __name__ == "__main__":
    unittest.main()
