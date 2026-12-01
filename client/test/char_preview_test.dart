import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shanara_ai_studio/screens/character_creation_screen.dart';

void main() {
  testWidgets('character creation preview renders', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: CharacterCreationScreen()));
    await tester.pumpAndSettle();
    expect(find.text('Create Character'), findsOneWidget);
  });
}
