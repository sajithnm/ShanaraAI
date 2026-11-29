import 'package:flutter_test/flutter_test.dart';

import 'package:shanara_ai_studio/main.dart';

void main() {
  testWidgets('app builds', (WidgetTester tester) async {
    await tester.pumpWidget(const ShanaraApp());
    expect(find.text('Shanara AI Studio'), findsOneWidget);
  });
}
