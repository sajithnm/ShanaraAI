import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:path_provider/path_provider.dart';

import '../models/character.dart';
import '../services/character_library.dart';

class CharacterImportScreen extends StatefulWidget {
  const CharacterImportScreen({this.characterId, super.key});

  final String? characterId;

  @override
  State<CharacterImportScreen> createState() => _CharacterImportScreenState();
}

class _CharacterImportScreenState extends State<CharacterImportScreen> {
  File? _pickedFile;
  final TextEditingController _nameController = TextEditingController();
  String _type = 'child';
  bool _saving = false;
  bool _loading = true;
  double _scale = 1.0;
  double _offsetX = 0.0;
  double _offsetY = 0.0;
  String? _existingImagePath;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    if (widget.characterId != null) {
      final map = await CharacterLibrary.load(widget.characterId!);
      if (map != null) {
        _nameController.text = map['name'] as String? ?? '';
        _type = map['type'] as String? ?? 'child';
        _existingImagePath = map['imagePath'] as String?;
        _scale = (map['imageScale'] as num?)?.toDouble() ?? 1.0;
        _offsetX = (map['imageOffsetX'] as num?)?.toDouble() ?? 0.0;
        _offsetY = (map['imageOffsetY'] as num?)?.toDouble() ?? 0.0;
        if (_existingImagePath != null && File(_existingImagePath!).existsSync()) {
          _pickedFile = File(_existingImagePath!);
        }
      }
    }
    if (!mounted) return;
    setState(() => _loading = false);
  }

  Future<void> _pickImage() async {
    final result = await FilePicker.pickFiles(type: FileType.image);
    if (result.isEmpty) return;
    final path = result.single.path;
    if (path == null) return;
    setState(() => _pickedFile = File(path));
  }

  Future<void> _save() async {
    final file = _pickedFile;
    if (file == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Select an image first')));
      return;
    }
    final name = _nameController.text.trim();
    if (name.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Enter a name')));
      return;
    }
    setState(() => _saving = true);
    try {
      final root = await getApplicationDocumentsDirectory();
      final charDir = Directory('${root.path}/characters');
      if (!await charDir.exists()) await charDir.create(recursive: true);
      final id = widget.characterId ?? (name.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-').isEmpty
          ? 'imported-${DateTime.now().millisecondsSinceEpoch}'
          : name.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-'));
      final safeId = id.isEmpty ? 'imported-${DateTime.now().millisecondsSinceEpoch}' : id;
      final ext = file.path.split('.').last.toLowerCase();
      final copied = File('${charDir.path}/$safeId.$ext');
      if (file.path != copied.path) {
        await file.copy(copied.path);
      }

      final character = Character(
        id: safeId,
        name: name,
        type: _type,
        imported: true,
        animationCapable: false,
        imagePath: copied.path,
        previewPath: copied.path,
        imageScale: _scale,
        imageOffsetX: _offsetX,
        imageOffsetY: _offsetY,
      );
      final saved = await CharacterLibrary.save(character);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Imported ${saved['name']}')));
      Navigator.of(context).pop(Character.fromJson(saved));
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Import failed: $error')));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    return Scaffold(
      appBar: AppBar(title: const Text('Import Character Image')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (_pickedFile != null)
            SizedBox(
              height: 220,
              child: Image.file(_pickedFile!, fit: BoxFit.contain),
            )
          else
            const SizedBox(
              height: 220,
              child: Center(child: Text('No image selected')),
            ),
          const SizedBox(height: 8),
          FilledButton.icon(onPressed: _pickImage, icon: const Icon(Icons.photo), label: const Text('Select image')),
          const SizedBox(height: 16),
          TextField(controller: _nameController, decoration: const InputDecoration(labelText: 'Character name')),
          const SizedBox(height: 8),
          DropdownButtonFormField<String>(
            initialValue: _type,
            decoration: const InputDecoration(labelText: 'Character type'),
            items: const <String>['child', 'adult', 'lady', 'teen', 'elder']
                .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                .toList(),
            onChanged: (v) {
              if (v == null) return;
              setState(() => _type = v);
            },
          ),
          const SizedBox(height: 16),
          Text('Position and scale', style: Theme.of(context).textTheme.titleMedium),
          Text('Scale: ${_scale.toStringAsFixed(2)}'),
          Slider(value: _scale, min: 0.5, max: 2.0, onChanged: (v) => setState(() => _scale = v)),
          Text('Offset X: ${_offsetX.toStringAsFixed(0)}'),
          Slider(value: _offsetX, min: -100, max: 100, onChanged: (v) => setState(() => _offsetX = v)),
          Text('Offset Y: ${_offsetY.toStringAsFixed(0)}'),
          Slider(value: _offsetY, min: -100, max: 100, onChanged: (v) => setState(() => _offsetY = v)),
          const SizedBox(height: 24),
          FilledButton.icon(
            onPressed: _saving ? null : _save,
            icon: _saving ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.save),
            label: Text(_saving ? 'Saving...' : 'Import character'),
          ),
        ],
      ),
    );
  }
}