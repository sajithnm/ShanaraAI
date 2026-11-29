import 'package:material_ui/material_ui.dart';

import 'screens/project_list_screen.dart';

void main() {
  runApp(const ShanaraApp());
}

class ShanaraApp extends StatelessWidget {
  const ShanaraApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Shanara AI Studio',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
        useMaterial3: true,
      ),
      home: const ProjectListScreen(),
    );
  }
}
