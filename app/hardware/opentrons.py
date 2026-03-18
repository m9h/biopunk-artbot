"""Opentrons OT-2 device — code-generation approach.

Generates .py protocol files for upload to OT-2.
Ports procedure_line_injector.py and art_processor.py from bioartbot.
"""

import math
import sys
import os
from app.hardware import OutputDevice


class ProcedureLineInjector:
    """Translates artpiece pixel data into Opentrons protocol instructions.

    Ported from bioartbot web/robot/procedure_line_injector.py.
    """

    def canvas_slot_generator(self):
        for slot in [1, 2, 3, 4, 5, 6, 7, 8, 9]:
            yield str(slot)

    def get_spacing(self, plate, grid_size):
        max_grid_position = {'x': grid_size['x'] - 1, 'y': grid_size['y'] - 1}
        if plate.get('shape') == 'round':
            aspect_ratio = max_grid_position['x'] / max_grid_position['y']
            angle = math.atan(aspect_ratio)
            x_max_mm = math.sin(angle) * plate['x_radius_mm']
            y_max_mm = math.cos(angle) * plate['y_radius_mm']
            wellspacing = x_max_mm * 2 / max_grid_position['x']
        else:
            x_wellspacing = plate['x_radius_mm'] * 2 / grid_size['x']
            y_wellspacing = plate['y_radius_mm'] * 2 / grid_size['y']
            wellspacing = min(x_wellspacing, y_wellspacing)
            x_max_mm = wellspacing * max_grid_position['x'] / 2
            y_max_mm = wellspacing * max_grid_position['y'] / 2
        well_radius = min(plate['x_radius_mm'], plate['y_radius_mm'])
        return well_radius, wellspacing, x_max_mm, y_max_mm

    def plate_location_map(self, coord, plate, well_radius, wellspacing, x_max_mm, y_max_mm):
        # Coordinates stored as [y, x]
        x = (wellspacing * coord[1] - x_max_mm) / well_radius
        y = (wellspacing * -coord[0] + y_max_mm) / well_radius
        z = plate.get('z_touch_position_frac', 1.0)
        return x, y, z

    def euclidean_distance(self, start, end):
        return math.sqrt((start[0] - end[0])**2 + (start[1] - end[1])**2)

    def min_dist_point(self, start, remaininglist, cache=None, required_gap=0):
        def point_close_to_cache(point):
            if cache:
                for cached_point in cache:
                    if round(self.euclidean_distance(cached_point, point), 5) < required_gap:
                        return True
            return False

        min_dist = sys.maxsize
        min_point = None
        for v in remaininglist:
            dist = self.euclidean_distance(start, v)
            if dist < min_dist and round(dist, 5) >= required_gap:
                if not point_close_to_cache(v):
                    min_dist = dist
                    min_point = v
        if min_point is None:
            min_point = self.min_dist_point(start, remaininglist, required_gap=0)
        return min_point

    def create_segments(self, full_list):
        if len(full_list) < 60:
            return [full_list]
        segments = []
        num_segments = 20
        x_num_segments = int(math.sqrt(num_segments))
        x_segment_length = int(len(full_list) / x_num_segments)
        full_list.sort(key=lambda x: x[0])
        x_segments = [full_list[i:i + x_segment_length]
                       for i in range(0, len(full_list), x_segment_length)]
        y_num_segments = int(math.ceil(num_segments / x_num_segments))
        for x_segment in x_segments:
            x_segment.sort(key=lambda x: x[1])
            y_segment_length = int(math.ceil(len(x_segment) / y_num_segments))
            y_segments = [x_segment[i:i + y_segment_length]
                           for i in range(0, len(x_segment), y_segment_length)]
            segments.extend(y_segments)
        return segments

    def optimize_print_order(self, pixel_list, units_per_mm):
        """Nearest-neighbor path optimization with 2mm drying gap."""
        ordered_list = []
        segments = self.create_segments(pixel_list)
        minimum_sequential_distance = 2 * units_per_mm

        for segment in segments:
            current = segment[0]
            ordered_list.append(current)
            cache = []
            segment.remove(current)
            while len(segment) != 0:
                closest = self.min_dist_point(
                    current, segment, cache,
                    required_gap=minimum_sequential_distance,
                )
                cache.append(closest)
                if len(cache) > 10:
                    cache.pop(0)
                segment.remove(closest)
                ordered_list.append(closest)
                current = closest
        return ordered_list

    def add_labware(self, template_string, labware):
        labware['tiprack'] = ('opentrons_96_tiprack_300ul'
                              if 'p300' in labware['pipette']
                              else 'opentrons_96_tiprack_20ul')
        procedure = template_string.replace('%%PALETTE GOES HERE%%', labware['palette'])
        procedure = procedure.replace('%%CANVAS GOES HERE%%', labware['canvas'])
        procedure = procedure.replace('%%PIPETTE GOES HERE%%', labware['pipette'])
        procedure = procedure.replace('%%TIPRACK GOES HERE%%', labware['tiprack'])
        return procedure

    def add_canvas_locations(self, template_string, artpieces):
        get_canvas_slot = self.canvas_slot_generator()
        canvas_locations = dict(zip(
            [artpiece.slug for artpiece in artpieces], get_canvas_slot,
        ))
        procedure = template_string.replace(
            '%%CANVAS LOCATIONS GO HERE%%', str(canvas_locations),
        )
        return procedure, canvas_locations

    def add_pixel_locations(self, template_string, artpieces, canvas):
        pixels_by_color = dict()
        for artpiece in artpieces:
            grid_size = artpiece.canvas_size
            well_radius, wellspacing, x_max_mm, y_max_mm = self.get_spacing(canvas, grid_size)
            for color_block in artpiece.color_blocks:
                pixel_list = self.optimize_print_order(
                    [self.plate_location_map(pixel, canvas, well_radius, wellspacing, x_max_mm, y_max_mm)
                     for pixel in color_block.coordinates],
                    units_per_mm=1 / well_radius,
                )
                if str(color_block.color_id) not in pixels_by_color:
                    pixels_by_color[str(color_block.color_id)] = dict()
                pixels_by_color[str(color_block.color_id)][artpiece.slug] = pixel_list
        procedure = template_string.replace('%%PIXELS GO HERE%%', str(pixels_by_color))
        return procedure

    def add_color_map(self, template_string, colors):
        color_map = {str(color.id): color.name for color in colors}
        procedure = template_string.replace('%%COLORS GO HERE%%', str(color_map))
        return procedure

    def add_all_lines(self, template_string, labware, artpieces, canvas, colors):
        procedure = self.add_labware(template_string, labware)
        procedure, canvas_locations = self.add_canvas_locations(procedure, artpieces)
        procedure = self.add_pixel_locations(procedure, artpieces, canvas)
        procedure = self.add_color_map(procedure, colors)
        return procedure, canvas_locations


class OpentronDevice(OutputDevice):
    """Opentrons OT-2 — generates .py protocol files."""

    def __init__(self, app=None):
        self.app = app
        self._injector = ProcedureLineInjector()
        self._template_dir = os.path.join(
            os.path.dirname(__file__), 'templates',
        )

    def status(self) -> dict:
        return {'state': 'disconnected', 'device': 'opentrons'}

    def execute(self, job) -> None:
        pass  # Phase 4: generate protocol file

    def cancel(self) -> None:
        pass
