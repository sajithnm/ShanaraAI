import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:path_provider/path_provider.dart';
import 'package:video_player/video_player.dart';

import '../models/project_manifest.dart';
import '../models/character.dart';
import 'character_creation_screen.dart';
import 'character_import_screen.dart';
import 'video_studio_screen.dart';
import '../services/project_store.dart';
import '../services/character_library.dart';
import '../services/share_service.dart';
import '../services/scene_generator.dart';

class ProjectEditorScreen extends StatefulWidget {
  const ProjectEditorScreen({required this.projectId, super.key});

  final String projectId;

  @override
  State<ProjectEditorScreen> createState() => _ProjectEditorScreenState();
}

class _ProjectEditorScreenState extends State<ProjectEditorScreen> {
  final ProjectStore _store = ProjectStore();
  ProjectManifest? _project;
  List<Character> _characters = [];
  bool _loading = true;
  String? _error;
  final TextEditingController _titleController = TextEditingController();
  final TextEditingController _storyController = TextEditingController();
  final TextEditingController _backendUrlController =
      TextEditingController(text: 'http://127.0.0.1:8000/render');
  final FlutterTts _tts = FlutterTts();

  bool _rendering = false;
  bool _savingVideo = false;
  String? _renderError;
  VideoPlayerController? _videoController;
  File? _videoFile;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _titleController.dispose();
    _storyController.dispose();
    _backendUrlController.dispose();
    _videoController?.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final project = await _store.loadProject(widget.projectId);
      final characterMaps = await CharacterLibrary.list();
      final characters = characterMaps.map(Character.fromJson).toList();
      _titleController.text = project.title;
      _storyController.text = (project.data['story'] as String?) ?? '';
      if (!mounted) return;
      setState(() {
        _project = project;
        _characters = characters;
        _loading = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.toString();
        _loading = false;
      });
    }
  }

  Future<void> _save() async {
    final project = _project;
    if (project == null) return;
    project.title = _titleController.text.trim();
    if (project.title.isEmpty) {
      _showError('Title must be a non-empty string');
      return;
    }
    project.data['story'] = _storyController.text;
    try {
      await _store.saveProject(project);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Project saved')));
    } catch (error) {
      _showError(error.toString());
    }
  }

  void _generateScenes() {
    final project = _project;
    if (project == null) return;
    final story = _storyController.text.trim();
    if (story.isEmpty) {
      _showError('Enter a story or script before generating scenes');
      return;
    }
    final scenes = SceneGenerator.generate(story, characters: _characters);
    project.scenes
      ..clear()
      ..addAll(scenes);
    project.timeline['sceneOrder'] = project.scenes.map((scene) => scene['id']).toList();
    project.data['story'] = _storyController.text;
    setState(() {});
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Generated ${project.scenes.length} scene(s)')),
    );
  }

  Future<void> _renderVideo() async {
    final project = _project;
    if (project == null) return;
    setState(() {
      _rendering = true;
      _renderError = null;
    });
    try {
      project.title = _titleController.text.trim();
      project.data['story'] = _storyController.text;
      await _store.saveProject(project);

      final uri = Uri.parse(_backendUrlController.text.trim());
      final response = await http
          .post(
            uri,
            headers: <String, String>{'Content-Type': 'application/json'},
            body: jsonEncode(project.toJson()),
          )
          .timeout(const Duration(minutes: 10));

      if (response.statusCode != 200) {
        throw Exception('Render failed: HTTP ${response.statusCode} ${response.body}');
      }

      final directory = await getApplicationDocumentsDirectory();
      final file = File('${directory.path}/rendered.mp4');
      await file.writeAsBytes(response.bodyBytes, flush: true);

      _videoController?.dispose();
      final controller = VideoPlayerController.file(file);
      await controller.initialize();
      await controller.setLooping(true);

      if (!mounted) return;
      setState(() {
        _videoFile = file;
        _videoController = controller;
        _rendering = false;
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Rendered video: ${file.path}')),
      );
    } on TimeoutException {
      if (!mounted) return;
      setState(() {
        _renderError = 'Render timed out after 10 minutes';
        _rendering = false;
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Render timed out after 10 minutes')),
      );
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _renderError = error.toString();
        _rendering = false;
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Render failed: $error')),
      );
    }
  }

  Future<void> _saveVideo() async {
    final file = _videoFile;
    if (file == null) {
      _showError('Render a video before saving');
      return;
    }
    setState(() {
      _savingVideo = true;
    });
    try {
      final bytes = await file.readAsBytes();
      final savedPath = await FilePicker.saveFile(
        dialogTitle: 'Save rendered video',
        fileName: 'shanara-output.mp4',
        bytes: bytes,
      );
      if (!mounted) return;
      if (savedPath == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Save cancelled')),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Saved video: $savedPath')),
        );
      }
    } catch (error) {
      if (!mounted) return;
      _showError('Save failed: $error');
    } finally {
      if (mounted) {
        setState(() {
          _savingVideo = false;
        });
      }
    }
  }

  void _addScene() {
    final project = _project;
    if (project == null) return;
    final sceneId = 'scene-${project.scenes.length + 1}';
    project.scenes.add(<String, dynamic>{
      'id': sceneId,
      'name': 'Scene ${project.scenes.length + 1}',
      'durationMs': 5000,
      'backgroundAssetId': null,
      'backgroundPrompt': 'colorful cartoon scene',
      'lightingPreset': 'studio',
      'expression': 'neutral',
      'camera': <String, dynamic>{
        'preset': 'medium',
        'position': <double>[0, 0, 5],
        'target': <double>[0, 0, 0],
      },
      'entities': <dynamic>[],
      'audioTracks': <dynamic>[],
      'textTracks': <dynamic>[
        <String, dynamic>{
          'id': 'subtitle-$sceneId',
          'kind': 'subtitle',
          'text': '',
          'startMs': 0,
          'endMs': 5000,
          'position': 'bottom',
          'style': 'default',
        }
      ],
      'transitionOut': <String, dynamic>{'type': 'cut', 'durationMs': 0},
      'cameraPreset': 'medium',
      'transitionType': 'cut',
    });
    project.timeline['sceneOrder'] = project.scenes.map((scene) => scene['id']).toList();
    setState(() {});
  }

  void _removeScene(int index) {
    final project = _project;
    if (project == null) return;
    final scene = project.scenes[index] as Map<String, dynamic>;
    project.scenes.removeAt(index);
    project.timeline['sceneOrder'] =
        (project.timeline['sceneOrder'] as List<dynamic>).where((id) => id != scene['id']).toList();
    setState(() {});
  }

  void _updateSceneDuration(int index, String value) {
    final project = _project;
    if (project == null) return;
    final duration = int.tryParse(value);
    if (duration == null || duration <= 0) return;
    (project.scenes[index] as Map<String, dynamic>)['durationMs'] = duration;
    final textTracks = (project.scenes[index] as Map<String, dynamic>)['textTracks'];
    if (textTracks is List) {
      for (final track in textTracks) {
        if (track is Map<String, dynamic>) {
          track['endMs'] = duration;
        }
      }
    }
    setState(() {});
  }

  void _updateSceneField(int index, String field, String value) {
    final project = _project;
    if (project == null) return;
    (project.scenes[index] as Map<String, dynamic>)[field] = value;
    if (field == 'title') {
      (project.scenes[index] as Map<String, dynamic>)['name'] = value;
    }
    setState(() {});
  }

  String _sceneField(int index, String field) {
    final project = _project;
    if (project == null) return '';
    final value = (project.scenes[index] as Map<String, dynamic>)[field];
    return value is String ? value : '';
  }

  Future<void> _importAudio() async {
    final project = _project;
    if (project == null) return;
    final result = await FilePicker.pickFiles(type: FileType.audio);
    if (result.isEmpty) return;
    final picked = result.single;
    final path = picked.path;
    if (path == null) {
      _showError('Unable to read the selected audio file');
      return;
    }
    final file = File(path);
    final size = await file.length();
    final assetId = 'audio-${project.assets.length + 1}';
    project.assets.add(<String, dynamic>{
      'id': assetId,
      'type': 'audio',
      'uri': path,
      'hash': '',
      'size': size,
      'license': null,
    });
    await _store.saveProject(project);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Imported audio as $assetId')));
    setState(() {});
  }

  Future<void> _generateVoice() async {
    final project = _project;
    if (project == null) return;
    final text = _storyController.text.trim();
    if (text.isEmpty) {
      _showError('Enter a story or script before generating voice');
      return;
    }
    try {
      final directory = await getApplicationDocumentsDirectory();
      final path = '${directory.path}/voice-${project.projectId}.wav';
      final result = await _tts.synthesizeToFile(text, path);
      if (result != 1) {
        throw Exception('Text-to-speech synthesis failed');
      }
      final file = File(path);
      final size = await file.length();
      final assetId = 'voice-${project.assets.length + 1}';
      project.assets.add(<String, dynamic>{
        'id': assetId,
        'type': 'voice',
        'uri': path,
        'hash': '',
        'size': size,
        'license': null,
      });
      await _store.saveProject(project);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Generated voice as $assetId')));
      setState(() {});
    } catch (error) {
      _showError(error.toString());
    }
  }

  Future<void> _createCharacterForScene(int index) async {
    final result = await Navigator.of(context).push<Character>(
      MaterialPageRoute(builder: (_) => const CharacterCreationScreen()),
    );
    if (result == null) return;
    await _load();
    final project = _project;
    if (project == null) return;
    final scene = project.scenes[index] as Map<String, dynamic>;
    scene['characterId'] = result.id;
    scene['characterProfile'] = Map<String, dynamic>.from(result.toJson());
    scene['character'] = result.name;
    setState(() {});
  }

  Future<void> _importCharacterForScene(int index) async {
    final result = await Navigator.of(context).push<Character>(
      MaterialPageRoute(builder: (_) => const CharacterImportScreen()),
    );
    if (result == null) return;
    await _load();
    final project = _project;
    if (project == null) return;
    final scene = project.scenes[index] as Map<String, dynamic>;
    scene['characterId'] = result.id;
    scene['characterProfile'] = Map<String, dynamic>.from(result.toJson());
    scene['character'] = result.name;
    setState(() {});
  }

  Future<void> _shareVideo() async {
    final file = _videoFile;
    if (file == null) return;
    try {
      await ShareService.shareFile(file.path);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Share sheet opened')));
    } catch (error) {
      if (!mounted) return;
      _showError('Share failed: $error');
    }
  }

  void _showError(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    if (_error != null) {
      return Scaffold(appBar: AppBar(), body: Center(child: Text(_error!)));
    }
    final project = _project!;
    return Scaffold(
      appBar: AppBar(
        title: Text(project.title),
        actions: [
          IconButton(icon: const Icon(Icons.save), onPressed: _save),
          IconButton(
            icon: const Icon(Icons.movie_creation),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => VideoStudioScreen(projectId: widget.projectId)),
            ),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(
            controller: _titleController,
            decoration: const InputDecoration(labelText: 'Project title'),
          ),
          const SizedBox(height: 8),
          DropdownButtonFormField<String>(
            // ignore: deprecated_member_use
            value: _project?.settings.aspectRatio ?? '16:9',
            decoration: const InputDecoration(labelText: 'Aspect ratio'),
            items: const <String>['16:9', '9:16', '1:1', '4:3']
                .map((value) => DropdownMenuItem<String>(value: value, child: Text(value)))
                .toList(),
            onChanged: (value) {
              if (value == null || _project == null) return;
              _project!.settings = ProjectSettings(
                resolution: _project!.settings.resolution,
                fps: _project!.settings.fps,
                aspectRatio: value,
              );
              setState(() {});
            },
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _storyController,
            minLines: 4,
            maxLines: 10,
            decoration: const InputDecoration(
              labelText: 'Story or script',
              alignLabelWithHint: true,
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              FilledButton.icon(
                onPressed: _generateScenes,
                icon: const Icon(Icons.auto_awesome),
                label: const Text('Generate scenes'),
              ),
              const SizedBox(width: 8),
              OutlinedButton.icon(
                onPressed: _addScene,
                icon: const Icon(Icons.add),
                label: const Text('Add scene'),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              OutlinedButton.icon(
                onPressed: _importAudio,
                icon: const Icon(Icons.audio_file),
                label: const Text('Import audio'),
              ),
              const SizedBox(width: 8),
              OutlinedButton.icon(
                onPressed: _generateVoice,
                icon: const Icon(Icons.record_voice_over),
                label: const Text('Generate voice'),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Text('Scenes', style: Theme.of(context).textTheme.titleMedium),
          if (project.scenes.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 24),
              child: Text('No scenes yet. Enter a story and generate scenes.'),
            ),
          for (var i = 0; i < project.scenes.length; i++)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Scene ${i + 1}', style: Theme.of(context).textTheme.titleSmall),
                    TextFormField(
                      initialValue: _sceneField(i, 'title'),
                      decoration: const InputDecoration(labelText: 'Title'),
                      onChanged: (value) => _updateSceneField(i, 'title', value),
                    ),
                    TextFormField(
                      initialValue: _sceneField(i, 'visualDescription'),
                      decoration: const InputDecoration(labelText: 'Visual description'),
                      minLines: 2,
                      maxLines: 4,
                      onChanged: (value) => _updateSceneField(i, 'visualDescription', value),
                    ),
                    TextFormField(
                      initialValue: _sceneField(i, 'character'),
                      decoration: const InputDecoration(labelText: 'Character'),
                      onChanged: (value) => _updateSceneField(i, 'character', value),
                    ),
                    TextFormField(
                      initialValue: _sceneField(i, 'action'),
                      decoration: const InputDecoration(labelText: 'Action'),
                      onChanged: (value) => _updateSceneField(i, 'action', value),
                    ),
                    DropdownButtonFormField<String>(
                      // ignore: deprecated_member_use
                      value: _sceneField(i, 'characterId').isEmpty ? null : _sceneField(i, 'characterId'),
                      decoration: const InputDecoration(labelText: 'Character'),
                      items: _characters
                          .map((c) => DropdownMenuItem<String>(
                                value: c.id,
                                child: Text(c.name),
                              ))
                          .toList(),
                      onChanged: (value) {
                        if (value == null) return;
                        final project = _project;
                        if (project == null) return;
                        final scene = project.scenes[i] as Map<String, dynamic>;
                        scene['characterId'] = value;
                        final char = _characters.firstWhere((c) => c.id == value, orElse: () => Character(id: value, name: value));
                        scene['characterProfile'] = Map<String, dynamic>.from(char.toJson());
                        scene['character'] = char.name;
                        setState(() {});
                      },
                    ),
                    Row(
                      children: [
                        OutlinedButton.icon(
                          onPressed: () => _createCharacterForScene(i),
                          icon: const Icon(Icons.add),
                          label: const Text('New'),
                        ),
                        const SizedBox(width: 8),
                        OutlinedButton.icon(
                          onPressed: () => _importCharacterForScene(i),
                          icon: const Icon(Icons.photo_library),
                          label: const Text('Import'),
                        ),
                      ],
                    ),
                    TextFormField(
                      initialValue: _sceneField(i, 'background'),
                      decoration: const InputDecoration(labelText: 'Background'),
                      onChanged: (value) => _updateSceneField(i, 'background', value),
                    ),
                    TextFormField(
                      initialValue: _sceneField(i, 'backgroundPrompt'),
                      decoration: const InputDecoration(labelText: 'Background prompt'),
                      minLines: 2,
                      maxLines: 4,
                      onChanged: (value) => _updateSceneField(i, 'backgroundPrompt', value),
                    ),
                    DropdownButtonFormField<String>(
                      // ignore: deprecated_member_use
                      value: _sceneField(i, 'cameraPreset').isEmpty ? 'medium' : _sceneField(i, 'cameraPreset'),
                      decoration: const InputDecoration(labelText: 'Camera preset'),
                      items: const <String>['wide', 'medium', 'close', 'zoom']
                          .map((value) => DropdownMenuItem<String>(value: value, child: Text(value)))
                          .toList(),
                      onChanged: (value) {
                        if (value == null) return;
                        final project = _project;
                        if (project == null) return;
                        final scene = project.scenes[i] as Map<String, dynamic>;
                        final camera = Map<String, dynamic>.from(scene['camera'] as Map);
                        camera['preset'] = value;
                        scene['camera'] = camera;
                        _updateSceneField(i, 'cameraPreset', value);
                      },
                    ),
                    DropdownButtonFormField<String>(
                      // ignore: deprecated_member_use
                      value: _sceneField(i, 'transitionType').isEmpty ? 'cut' : _sceneField(i, 'transitionType'),
                      decoration: const InputDecoration(labelText: 'Transition'),
                      items: const <String>['cut', 'fade', 'dissolve']
                          .map((value) => DropdownMenuItem<String>(value: value, child: Text(value)))
                          .toList(),
                      onChanged: (value) {
                        if (value == null) return;
                        final project = _project;
                        if (project == null) return;
                        final scene = project.scenes[i] as Map<String, dynamic>;
                        scene['transitionOut'] = <String, dynamic>{'type': value, 'durationMs': 500};
                        _updateSceneField(i, 'transitionType', value);
                      },
                    ),
                    TextFormField(
                      initialValue: _sceneField(i, 'dialogue'),
                      decoration: const InputDecoration(labelText: 'Dialogue'),
                      minLines: 2,
                      maxLines: 4,
                      onChanged: (value) => _updateSceneField(i, 'dialogue', value),
                    ),
                    TextFormField(
                      initialValue: (project.scenes[i] as Map<String, dynamic>)['durationMs'].toString(),
                      decoration: const InputDecoration(labelText: 'Duration (ms)'),
                      keyboardType: TextInputType.number,
                      onChanged: (value) => _updateSceneDuration(i, value),
                    ),
                    Align(
                      alignment: Alignment.centerRight,
                      child: IconButton(
                        icon: const Icon(Icons.delete_outline),
                        onPressed: () => _removeScene(i),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 16),
          TextField(
            controller: _backendUrlController,
            decoration: const InputDecoration(
              labelText: 'Render backend URL',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 8),
          FilledButton.icon(
            onPressed: _rendering ? null : _renderVideo,
            icon: _rendering
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.movie),
            label: Text(_rendering ? 'Rendering...' : 'Render video'),
          ),
          if (_renderError != null) ...[
            const SizedBox(height: 8),
            Text(_renderError!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          ],
          if (_videoController != null && _videoController!.value.isInitialized) ...[
            const SizedBox(height: 16),
            AspectRatio(
              aspectRatio: _videoController!.value.aspectRatio,
              child: VideoPlayer(_videoController!),
            ),
            Row(
              children: [
                IconButton(
                  icon: Icon(_videoController!.value.isPlaying ? Icons.pause : Icons.play_arrow),
                  onPressed: () {
                    setState(() {
                      if (_videoController!.value.isPlaying) {
                        _videoController!.pause();
                      } else {
                        _videoController!.play();
                      }
                    });
                  },
                ),
                if (_videoFile != null)
                  Expanded(
                    child: Text(
                      _videoFile!.path,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 8),
            FilledButton.icon(
              onPressed: _savingVideo ? null : _saveVideo,
              icon: _savingVideo
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.download),
              label: Text(_savingVideo ? 'Saving...' : 'Save / Download MP4'),
            ),
            const SizedBox(height: 8),
            OutlinedButton.icon(
              onPressed: _videoFile == null ? null : _shareVideo,
              icon: const Icon(Icons.share),
              label: const Text('Share MP4'),
            ),
          ],
        ],
      ),
    );
  }
}
