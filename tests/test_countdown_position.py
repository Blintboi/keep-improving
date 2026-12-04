"""A running countdown keeps its saved location across event/label changes."""
from dataclasses import replace
import math
import re
import unittest
from unittest.mock import Mock,patch
from PySide6.QtCore import QRect,QRectF
from PySide6.QtGui import QImage
import test_overlay as fixture
from gametime.timer_view import LABELS,TimerView
from gametime.overlay import CountdownOverlay,countdown_labels,countdown_size,placement
from gametime import rtss_timer


class CountdownPositionTests(unittest.TestCase):
    setUpClass=classmethod(fixture.OverlayInterfaceTests.setUpClass.__func__)
    setUp=fixture.OverlayInterfaceTests.setUp
    tearDown=fixture.OverlayInterfaceTests.tearDown
    pump=fixture.OverlayInterfaceTests.pump

    def test_event_and_optional_detail_changes_keep_window_and_digits_in_place(self):
        overlay=self.app.overlay
        for language in ('hu','en'):
            self.app.set_language(language)
            for x,y in ((0,1),(1,0),(.83,.12),(.5,.5)):
                settings=replace(self.settings,overlay_x=x,overlay_y=y)
                baseline=None
                for event in LABELS:
                    for total in (7200,1200,math.inf):
                        with self.subTest(language=language,position=(x,y),event=event,total=total):
                            timer=TimerView('same-budget','Fixture',event,1200,total)
                            overlay.present(1200,0,settings,self.qt.primaryScreen(),timer=timer)
                            painter=Mock()
                            with patch('gametime.overlay.QPainter',return_value=painter): overlay.paintEvent(None)
                            digits=QRectF(painter.drawText.call_args.args[0])
                            actual=(overlay.geometry(),digits)
                            if baseline is None: baseline=actual
                            self.assertEqual(actual,baseline)
                            overlay.hide()

    def test_saved_position_survives_save_restart_and_display_resize(self):
        self.app.overlay_picker.set_position(.83,.12)
        self.app.save_settings()
        saved=self.store.settings()
        for language in ('hu','en'):
            self.app.set_language(language)
            for size in (8,25,48,72):
                settings=replace(saved,overlay_font_size=size)
                screen=Mock()
                for area in (QRect(0,0,1920,1080),QRect(0,0,1280,720),QRect(0,0,1920,1080)):
                    screen.geometry.return_value=area
                    expected=countdown_size(size,self.app.overlay,labels=countdown_labels(self.app.t))
                    original=None
                    for event,total in (('break',7200),('quota',1200)):
                        overlay=CountdownOverlay(self.app)
                        try:
                            overlay.present(1200,0,settings,screen,timer=TimerView('same','Fixture',event,1200,total))
                            self.assertEqual(overlay.size(),expected)
                            self.assertEqual((overlay.x(),overlay.y()),placement(area,expected,.83,.12))
                            self.assertTrue(area.contains(overlay.geometry()))
                            if original is None: original=overlay.geometry()
                            self.assertEqual(overlay.geometry(),original)
                        finally: overlay.close(); overlay.deleteLater()
        self.assertEqual((self.store.settings().overlay_x,self.store.settings().overlay_y),(.83,.12))

    def test_rtss_sprite_bounds_and_digit_positions_stay_fixed_for_all_events(self):
        self.addCleanup(rtss_timer.clear)
        sprites=r'<P=(\d+),(\d+)><I=(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)>'
        for language in ('hu','en'):
            self.app.set_language(language)
            labels=countdown_labels(self.app.t)
            for font_size in (25,48):
                expected=countdown_size(font_size,labels=labels)
                baseline=None
                for event in LABELS:
                    for total in (7200,1200,math.inf):
                        timer=TimerView('same','Fixture',event,1200,total)
                        markup=rtss_timer.countdown(1200,font_size,'#ffffff',.72,timer.label(self.app.t),timer.secondary(self.app.t),labels=labels)
                        atlas=next(reversed(rtss_timer._cache.values()))
                        parts=[tuple(map(int,part)) for part in re.findall(sprites,markup)]
                        x,y,w,h,sx,sy,sw,sh=parts[0]
                        self.assertEqual((x,y,w,h,sw,sh),(0,0,expected.width(),expected.height(),1,1))
                        image=QImage(str(atlas.directory.name)+'/timer.png')
                        self.assertEqual(image.pixelColor(sx,sy).alpha(),0)
                        # Identify the eight primary digits from their atlas row.
                        main_y=atlas.parts['large0'][1]
                        digits=tuple(part[:4] for part in parts[1:] if part[5]==main_y)
                        self.assertEqual(len(digits),8)
                        if baseline is None: baseline=digits
                        self.assertEqual(digits,baseline)
                        self.assertTrue(all(px+pw<=w and py+ph<=h for px,py,pw,ph,*_ in parts))
                with patch.object(rtss_timer,'Atlas',side_effect=AssertionError('tick rebuilt atlas')):
                    rtss_timer.countdown(1199,font_size,'#ffffff',.72,timer.label(self.app.t),timer.secondary(self.app.t),labels=labels)


if __name__=='__main__': unittest.main()
