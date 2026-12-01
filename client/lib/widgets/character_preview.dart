import 'package:material_ui/material_ui.dart';

import '../models/character.dart';
import '../services/character_renderer.dart';

class CharacterPreview extends StatelessWidget {
  const CharacterPreview({super.key, required this.character, this.size = 180});

  final Character character;
  final double size;

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      size: Size(size, size),
      painter: _CharacterCustomPainter(character: character, size: size),
    );
  }
}

class _CharacterCustomPainter extends CustomPainter {
  _CharacterCustomPainter({required this.character, required this.size});

  final Character character;
  final double size;

  @override
  void paint(Canvas canvas, Size canvasSize) {
    final renderer = CharacterPainter(character: character, size: size);
    renderer.paint(canvas, canvasSize);
  }

  @override
  bool shouldRepaint(covariant _CharacterCustomPainter oldDelegate) {
    return oldDelegate.character != character || oldDelegate.size != size;
  }
}