import 'dart:typed_data';
import 'dart:ui' as ui;
import 'package:flutter/painting.dart';

import '../models/character.dart';

/// Procedural 2D cartoon character rendering used for live previews and saved thumbnails.
class CharacterRenderer {
  static Future<Uint8List> renderPng(Character character, {int size = 256}) async {
    final recorder = ui.PictureRecorder();
    final canvas = ui.Canvas(recorder, ui.Rect.fromLTWH(0, 0, size.toDouble(), size.toDouble()));
    final painter = CharacterPainter(character: character, size: size.toDouble());
    painter.paint(canvas, ui.Size(size.toDouble(), size.toDouble()));
    final picture = recorder.endRecording();
    final image = await picture.toImage(size, size);
    final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
    image.dispose();
    picture.dispose();
    if (byteData == null) {
      throw StateError('Unable to encode character preview');
    }
    return byteData.buffer.asUint8List();
  }
}

class CharacterPainter {
  CharacterPainter({required this.character, required this.size});

  final Character character;
  final double size;

  ui.Color _color(String hex, [ui.Color fallback = const ui.Color(0xFFCCCCCC)]) {
    final value = hex.trim();
    if (!value.startsWith('#')) return fallback;
    final body = value.substring(1);
    if (body.length == 3) {
      final expanded = body.split('').map((c) => c + c).join();
      return ui.Color(int.parse('FF$expanded', radix: 16));
    }
    if (body.length == 6) {
      return ui.Color(int.parse('FF$body', radix: 16));
    }
    return fallback;
  }

  void paint(ui.Canvas canvas, ui.Size canvasSize) {
    final s = size;
    // Background circle.
    final bg = ui.Paint()..color = const ui.Color(0xFFE2E8F0);
    canvas.drawCircle(ui.Offset(s / 2, s / 2), s / 2, bg);

    final skin = _color(character.skinColor);
    final hair = _color(character.hairColor);
    final eye = _color(character.eyeColor);
    final mouth = _color(character.mouthColor);
    final shirt = _color(character.shirtColor);
    final pants = _color(character.pantsColor);
    final shoes = _color(character.shoeColor);
    final accent = _color(character.accentColor);

    final child = character.type == 'child';
    final headRadius = child ? s * 0.24 : s * 0.22;
    final headCenter = ui.Offset(s / 2, s * 0.34);
    final bodyTop = s * 0.52;
    final bodyWidth = child ? s * 0.34 : s * 0.30;
    final bodyHeight = child ? s * 0.26 : s * 0.30;

    // Body / clothing.
    final shirtPaint = ui.Paint()..color = shirt;
    final bodyRect = ui.RRect.fromRectAndRadius(
      ui.Rect.fromCenter(center: ui.Offset(s / 2, bodyTop + bodyHeight / 2), width: bodyWidth, height: bodyHeight),
      ui.Radius.circular(s * 0.08),
    );
    canvas.drawRRect(bodyRect, shirtPaint);

    // Legs.
    final pantsPaint = ui.Paint()
      ..color = pants
      ..strokeWidth = s * 0.06
      ..strokeCap = ui.StrokeCap.round;
    canvas.drawLine(ui.Offset(s / 2 - bodyWidth * 0.25, bodyTop + bodyHeight), ui.Offset(s / 2 - bodyWidth * 0.25, s * 0.86), pantsPaint);
    canvas.drawLine(ui.Offset(s / 2 + bodyWidth * 0.25, bodyTop + bodyHeight), ui.Offset(s / 2 + bodyWidth * 0.25, s * 0.86), pantsPaint);

    // Shoes.
    final shoePaint = ui.Paint()..color = shoes;
    canvas.drawOval(ui.Rect.fromCenter(center: ui.Offset(s / 2 - bodyWidth * 0.25, s * 0.88), width: s * 0.12, height: s * 0.06), shoePaint);
    canvas.drawOval(ui.Rect.fromCenter(center: ui.Offset(s / 2 + bodyWidth * 0.25, s * 0.88), width: s * 0.12, height: s * 0.06), shoePaint);

    // Arms.
    final armPaint = ui.Paint()
      ..color = skin
      ..strokeWidth = s * 0.05
      ..strokeCap = ui.StrokeCap.round;
    canvas.drawLine(ui.Offset(s / 2 - bodyWidth / 2, bodyTop + s * 0.04), ui.Offset(s / 2 - bodyWidth / 2 - s * 0.12, bodyTop + bodyHeight * 0.7), armPaint);
    canvas.drawLine(ui.Offset(s / 2 + bodyWidth / 2, bodyTop + s * 0.04), ui.Offset(s / 2 + bodyWidth / 2 + s * 0.12, bodyTop + bodyHeight * 0.7), armPaint);

    // Head shape.
    final skinPaint = ui.Paint()..color = skin;
    ui.Rect headRect;
    if (character.faceShape == 'oval') {
      headRect = ui.Rect.fromCenter(center: headCenter, width: headRadius * 2 * 0.9, height: headRadius * 2 * 1.15);
    } else if (character.faceShape == 'square') {
      headRect = ui.Rect.fromCenter(center: headCenter, width: headRadius * 2, height: headRadius * 2);
    } else {
      headRect = ui.Rect.fromCenter(center: headCenter, width: headRadius * 2, height: headRadius * 2);
    }
    if (character.faceShape == 'square') {
      canvas.drawRRect(ui.RRect.fromRectAndRadius(headRect, ui.Radius.circular(s * 0.04)), skinPaint);
    } else {
      canvas.drawOval(headRect, skinPaint);
    }

    // Hair.
    _drawHair(canvas, headCenter, headRadius, hair, s);

    // Eyes.
    _drawEyes(canvas, headCenter, headRadius, eye, s);

    // Mouth.
    final mouthPaint = ui.Paint()
      ..color = mouth
      ..style = ui.PaintingStyle.stroke
      ..strokeWidth = s * 0.012;
    final mouthRect = ui.Rect.fromCenter(center: ui.Offset(s / 2, headCenter.dy + headRadius * 0.35), width: headRadius * 0.9, height: headRadius * 0.5);
    if (character.eyeStyle == 'sleepy') {
      canvas.drawArc(mouthRect, 0.2, 2.7, false, mouthPaint);
    } else {
      canvas.drawArc(mouthRect, 0.1, 3.0, false, mouthPaint);
    }

    // Accessory.
    _drawAccessory(canvas, headCenter, headRadius, accent, s);

    // Name label.
    final textPainter = TextPainter(
      text: TextSpan(
        text: character.name,
        style: TextStyle(color: const ui.Color(0xFF1F2937), fontSize: s * 0.08, fontWeight: FontWeight.bold),
      ),
      textDirection: TextDirection.ltr,
    );
    textPainter.layout(maxWidth: s);
    textPainter.paint(canvas, ui.Offset((s - textPainter.width) / 2, s * 0.93));
  }

  void _drawHair(ui.Canvas canvas, ui.Offset center, double radius, ui.Color hair, double s) {
    final paint = ui.Paint()..color = hair;
    final style = character.hairStyle;
    if (style == 'bald') return;
    if (style == 'long') {
      canvas.drawOval(ui.Rect.fromCenter(center: ui.Offset(center.dx, center.dy - radius * 0.1), width: radius * 2.2, height: radius * 2.4), paint);
      // face opening
      final erase = ui.Paint()..color = _color(character.skinColor);
      canvas.drawOval(ui.Rect.fromCenter(center: center, width: radius * 1.9, height: radius * 1.9), erase);
    } else if (style == 'curly') {
      for (var i = 0; i < 8; i++) {
        canvas.drawCircle(ui.Offset(center.dx + radius * 0.9 * (i.isEven ? 1 : -1) * 0.7, center.dy - radius * 0.6 + (i % 3) * radius * 0.2), radius * 0.45, paint);
      }
      canvas.drawArc(ui.Rect.fromCenter(center: center, width: radius * 2.1, height: radius * 2.1), 3.14, 3.14, true, paint);
    } else if (style == 'pigtails') {
      canvas.drawArc(ui.Rect.fromCenter(center: center, width: radius * 2.1, height: radius * 2.1), 3.14, 3.14, true, paint);
      canvas.drawCircle(ui.Offset(center.dx - radius * 1.1, center.dy), radius * 0.4, paint);
      canvas.drawCircle(ui.Offset(center.dx + radius * 1.1, center.dy), radius * 0.4, paint);
    } else if (style == 'ponytail') {
      canvas.drawArc(ui.Rect.fromCenter(center: center, width: radius * 2.1, height: radius * 2.1), 3.14, 3.14, true, paint);
      canvas.drawOval(ui.Rect.fromCenter(center: ui.Offset(center.dx, center.dy + radius * 1.3), width: radius * 0.7, height: radius * 1.2), paint);
    } else {
      // short (default)
      canvas.drawArc(ui.Rect.fromCenter(center: center, width: radius * 2.1, height: radius * 2.1), 3.14, 3.14, true, paint);
    }
  }

  void _drawEyes(ui.Canvas canvas, ui.Offset center, double radius, ui.Color eye, double s) {
    final eyePaint = ui.Paint()..color = eye;
    final white = ui.Paint()..color = const ui.Color(0xFFFFFFFF);
    double eyeSize = radius * 0.28;
    if (character.eyeStyle == 'large') eyeSize = radius * 0.38;
    if (character.eyeStyle == 'almond') eyeSize = radius * 0.24;
    final left = ui.Offset(center.dx - radius * 0.35, center.dy - radius * 0.1);
    final right = ui.Offset(center.dx + radius * 0.35, center.dy - radius * 0.1);
    for (final e in <ui.Offset>[left, right]) {
      canvas.drawCircle(e, eyeSize * 1.3, white);
      canvas.drawCircle(e, eyeSize, eyePaint);
    }
    // sleepy lids
    if (character.eyeStyle == 'sleepy') {
      final lid = ui.Paint()
        ..color = _color(character.skinColor)
        ..style = ui.PaintingStyle.fill;
      for (final e in <ui.Offset>[left, right]) {
        canvas.drawOval(ui.Rect.fromCenter(center: ui.Offset(e.dx, e.dy - eyeSize * 0.6), width: eyeSize * 2.6, height: eyeSize * 1.2), lid);
      }
    }
  }

  void _drawAccessory(ui.Canvas canvas, ui.Offset center, double radius, ui.Color accent, double s) {
    final paint = ui.Paint()..color = accent;
    switch (character.accessory) {
      case 'bow':
        canvas.drawCircle(ui.Offset(center.dx - radius * 0.5, center.dy - radius * 1.0), radius * 0.25, paint);
        canvas.drawCircle(ui.Offset(center.dx + radius * 0.5, center.dy - radius * 1.0), radius * 0.25, paint);
        break;
      case 'hat':
        canvas.drawRRect(
          ui.RRect.fromRectAndRadius(
            ui.Rect.fromLTWH(center.dx - radius, center.dy - radius * 1.6, radius * 2, radius * 0.7),
            ui.Radius.circular(s * 0.04),
          ),
          paint,
        );
        break;
      case 'glasses':
        final gp = ui.Paint()
          ..color = const ui.Color(0xFF111827)
          ..style = ui.PaintingStyle.stroke
          ..strokeWidth = s * 0.01;
        canvas.drawCircle(ui.Offset(center.dx - radius * 0.35, center.dy - radius * 0.1), radius * 0.32, gp);
        canvas.drawCircle(ui.Offset(center.dx + radius * 0.35, center.dy - radius * 0.1), radius * 0.32, gp);
        canvas.drawLine(ui.Offset(center.dx - radius * 0.03, center.dy - radius * 0.1), ui.Offset(center.dx + radius * 0.03, center.dy - radius * 0.1), gp);
        break;
      case 'ribbon':
        canvas.drawArc(ui.Rect.fromCenter(center: ui.Offset(center.dx, center.dy - radius * 1.1), width: radius * 1.2, height: radius * 0.6), 0, 3.14, true, paint);
        break;
      default:
        break;
    }
  }
}