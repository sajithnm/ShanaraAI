import 'package:material_ui/material_ui.dart';

class ColorPickerField extends StatefulWidget {
  const ColorPickerField({super.key, required this.label, required this.controller});

  final String label;
  final TextEditingController controller;

  @override
  State<ColorPickerField> createState() => _ColorPickerFieldState();
}

class _ColorPickerFieldState extends State<ColorPickerField> {
  static const List<String> _presets = <String>[
    '#fde68a', '#fca5a5', '#86efac', '#93c5fd', '#c4b5fd', '#fdba74',
    '#78350f', '#111827', '#ffffff', '#ef4444', '#22c55e', '#3b82f6',
    '#a855f7', '#f59e0b', '#64748b', '#0f172a',
  ];

  Color _parse(String hex) {
    final value = hex.trim();
    if (!value.startsWith('#')) return Colors.grey;
    final body = value.substring(1);
    if (body.length == 3) {
      final expanded = body.split('').map((c) => c + c).join();
      return Color(int.parse('FF$expanded', radix: 16));
    }
    if (body.length == 6) {
      return Color(int.parse('FF$body', radix: 16));
    }
    return Colors.grey;
  }

  Future<void> _pick() async {
    final selected = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('Pick ${widget.label}'),
        content: SizedBox(
          width: 280,
          child: Wrap(
            spacing: 8,
            runSpacing: 8,
            children: _presets.map((color) {
              return GestureDetector(
                onTap: () => Navigator.pop(context, color),
                child: Container(
                  width: 40,
                  height: 40,
                  decoration: BoxDecoration(
                    color: _parse(color),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: Colors.black12),
                  ),
                ),
              );
            }).toList(),
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
        ],
      ),
    );
    if (selected != null) {
      widget.controller.text = selected;
      setState(() {});
    }
  }

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: TextField(
            controller: widget.controller,
            decoration: InputDecoration(labelText: widget.label),
            onChanged: (_) => setState(() {}),
          ),
        ),
        const SizedBox(width: 8),
        GestureDetector(
          onTap: _pick,
          child: Container(
            width: 36,
            height: 36,
            decoration: BoxDecoration(
              color: _parse(widget.controller.text),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: Colors.black26),
            ),
          ),
        ),
      ],
    );
  }
}