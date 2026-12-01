import 'package:material_ui/material_ui.dart';

import '../models/character.dart';
import '../services/character_library.dart';
import '../widgets/character_preview.dart';
import '../widgets/color_picker_field.dart';

class CharacterCreationScreen extends StatefulWidget {
  const CharacterCreationScreen({this.characterId, super.key});

  final String? characterId;

  @override
  State<CharacterCreationScreen> createState() => _CharacterCreationScreenState();
}

class _CharacterCreationScreenState extends State<CharacterCreationScreen> {
  Character? _character;
  bool _loading = true;
  bool _saving = false;

  final TextEditingController _nameController = TextEditingController();

  String _type = 'child';
  String _style = 'cartoon';
  String _bodyType = 'average';
  String _faceShape = 'round';
  String _hairStyle = 'short';
  String _eyeStyle = 'round';
  String _clothingStyle = 'casual';
  String _accessory = 'none';

  final TextEditingController _skinController = TextEditingController(text: '#fde68a');
  final TextEditingController _hairController = TextEditingController(text: '#78350f');
  final TextEditingController _eyeController = TextEditingController(text: '#111827');
  final TextEditingController _mouthController = TextEditingController(text: '#7f1d1d');
  final TextEditingController _shirtController = TextEditingController(text: '#6366f1');
  final TextEditingController _pantsController = TextEditingController(text: '#1e40af');
  final TextEditingController _shoeController = TextEditingController(text: '#111827');
  final TextEditingController _accentController = TextEditingController(text: '#f59e0b');

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    if (widget.characterId != null) {
      final map = await CharacterLibrary.load(widget.characterId!);
      final character = map == null ? null : Character.fromJson(map);
      if (character != null) {
        _character = character;
        _nameController.text = character.name;
        _type = character.type;
        _style = character.style;
        _bodyType = character.bodyType;
        _faceShape = character.faceShape;
        _hairStyle = character.hairStyle;
        _eyeStyle = character.eyeStyle;
        _clothingStyle = character.clothingStyle;
        _accessory = character.accessory;
        _skinController.text = character.skinColor;
        _hairController.text = character.hairColor;
        _eyeController.text = character.eyeColor;
        _mouthController.text = character.mouthColor;
        _shirtController.text = character.shirtColor;
        _pantsController.text = character.pantsColor;
        _shoeController.text = character.shoeColor;
        _accentController.text = character.accentColor;
      }
    }
    _character ??= Character(id: _nameController.text.trim().isEmpty ? 'new-character' : _nameController.text, name: 'New Character');
    setState(() => _loading = false);
  }

  Character _buildCharacter() {
    final name = _nameController.text.trim().isEmpty ? 'Unnamed Character' : _nameController.text.trim();
    final id = _character?.id ?? name;
    return Character(
      id: id,
      name: name,
      type: _type,
      style: _style,
      bodyType: _bodyType,
      faceShape: _faceShape,
      hairStyle: _hairStyle,
      eyeStyle: _eyeStyle,
      clothingStyle: _clothingStyle,
      accessory: _accessory,
      skinColor: _skinController.text.trim(),
      hairColor: _hairController.text.trim(),
      eyeColor: _eyeController.text.trim(),
      mouthColor: _mouthController.text.trim(),
      shirtColor: _shirtController.text.trim(),
      pantsColor: _pantsController.text.trim(),
      shoeColor: _shoeController.text.trim(),
      accentColor: _accentController.text.trim(),
      previewPath: _character?.previewPath,
    );
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    try {
      final character = _buildCharacter();
      final savedMap = await CharacterLibrary.save(character);
      final saved = Character.fromJson(savedMap);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Saved ${saved.name}')));
      Navigator.of(context).pop(saved);
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Save failed: $error')));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _skinController.dispose();
    _hairController.dispose();
    _eyeController.dispose();
    _mouthController.dispose();
    _shirtController.dispose();
    _pantsController.dispose();
    _shoeController.dispose();
    _accentController.dispose();
    super.dispose();
  }

  Widget _dropdown(String label, String value, List<String> options, ValueChanged<String> onChanged) {
    return DropdownButtonFormField<String>(
      initialValue: value,
      decoration: InputDecoration(labelText: label),
      items: options.map((v) => DropdownMenuItem(value: v, child: Text(v))).toList(),
      onChanged: (v) {
        if (v == null) return;
        onChanged(v);
        setState(() {});
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    final character = _buildCharacter();
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.characterId == null ? 'Create Character' : 'Edit Character'),
        actions: [
          IconButton(
            icon: const Icon(Icons.save),
            onPressed: _saving ? null : _save,
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Center(child: CharacterPreview(character: character, size: 200)),
          const SizedBox(height: 16),
          TextField(
            controller: _nameController,
            decoration: const InputDecoration(labelText: 'Name'),
            onChanged: (_) => setState(() {}),
          ),
          const SizedBox(height: 8),
          _dropdown('Character type', _type, const <String>['child', 'adult'], (v) => _type = v),
          const SizedBox(height: 8),
          _dropdown('Style', _style, const <String>['cartoon', 'storybook', 'adventure'], (v) => _style = v),
          const SizedBox(height: 8),
          _dropdown('Body type', _bodyType, const <String>['slim', 'average', 'chubby'], (v) => _bodyType = v),
          const SizedBox(height: 8),
          _dropdown('Face shape', _faceShape, const <String>['round', 'oval', 'square'], (v) => _faceShape = v),
          const SizedBox(height: 8),
          _dropdown('Hair style', _hairStyle, const <String>['bald', 'short', 'long', 'curly', 'pigtails', 'ponytail'], (v) => _hairStyle = v),
          const SizedBox(height: 8),
          _dropdown('Eye style', _eyeStyle, const <String>['round', 'large', 'almond', 'sleepy'], (v) => _eyeStyle = v),
          const SizedBox(height: 8),
          _dropdown('Clothing style', _clothingStyle, const <String>['casual', 'dress', 'uniform', 'pajamas'], (v) => _clothingStyle = v),
          const SizedBox(height: 8),
          _dropdown('Accessory', _accessory, const <String>['none', 'bow', 'hat', 'glasses', 'ribbon'], (v) => _accessory = v),
          const SizedBox(height: 16),
          Text('Colors', style: Theme.of(context).textTheme.titleMedium),
          ColorPickerField(label: 'Skin color', controller: _skinController),
          ColorPickerField(label: 'Hair color', controller: _hairController),
          ColorPickerField(label: 'Eye color', controller: _eyeController),
          ColorPickerField(label: 'Mouth color', controller: _mouthController),
          ColorPickerField(label: 'Shirt color', controller: _shirtController),
          ColorPickerField(label: 'Pants color', controller: _pantsController),
          ColorPickerField(label: 'Shoe color', controller: _shoeController),
          ColorPickerField(label: 'Accent color', controller: _accentController),
          const SizedBox(height: 24),
          FilledButton.icon(
            onPressed: _saving ? null : _save,
            icon: _saving
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.save),
            label: Text(_saving ? 'Saving...' : 'Save character'),
          ),
        ],
      ),
    );
  }
}