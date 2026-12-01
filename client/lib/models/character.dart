import 'dart:convert';

class Character {
  Character({
    required this.id,
    required this.name,
    this.type = 'child',
    this.style = 'cartoon',
    this.bodyType = 'average',
    this.faceShape = 'round',
    this.hairStyle = 'short',
    this.eyeStyle = 'round',
    this.clothingStyle = 'casual',
    this.accessory = 'none',
    this.skinColor = '#fde68a',
    this.hairColor = '#78350f',
    this.eyeColor = '#111827',
    this.mouthColor = '#7f1d1d',
    this.shirtColor = '#6366f1',
    this.pantsColor = '#1e40af',
    this.shoeColor = '#111827',
    this.accentColor = '#f59e0b',
    this.previewPath,
    this.imagePath,
    this.parts,
    this.imageScale = 1.0,
    this.imageOffsetX = 0.0,
    this.imageOffsetY = 0.0,
    this.imported = false,
    this.animationCapable = true,
    this.voiceProfile = const <String, dynamic>{'voice': 'en', 'speed': 175, 'pitch': 50},
    String? createdAt,
    String? updatedAt,
  })  : createdAt = createdAt ?? DateTime.now().toIso8601String(),
        updatedAt = updatedAt ?? DateTime.now().toIso8601String();

  final String id;
  String name;
  String type; // child, adult
  String style; // cartoon, storybook, etc.
  String bodyType; // slim, average, chubby
  String faceShape; // round, oval, square
  String hairStyle; // bald, short, long, curly, pigtails, ponytail
  String eyeStyle; // round, large, almond, sleepy
  String clothingStyle; // casual, dress, uniform, pajamas
  String accessory; // none, bow, hat, glasses, ribbon
  String skinColor;
  String hairColor;
  String eyeColor;
  String mouthColor;
  String shirtColor;
  String pantsColor;
  String shoeColor;
  String accentColor;
  String? previewPath;
  String? imagePath;
  Map<String, String>? parts; // head, body, arms, legs image paths
  double imageScale;
  double imageOffsetX;
  double imageOffsetY;
  bool imported;
  bool animationCapable;
  Map<String, dynamic> voiceProfile;
  String createdAt;
  String updatedAt;

  String get characterType => type;

  Map<String, dynamic> toJson() => <String, dynamic>{
        'id': id,
        'name': name,
        'type': type,
        'style': style,
        'bodyType': bodyType,
        'faceShape': faceShape,
        'hairStyle': hairStyle,
        'eyeStyle': eyeStyle,
        'clothingStyle': clothingStyle,
        'accessory': accessory,
        'skinColor': skinColor,
        'hairColor': hairColor,
        'eyeColor': eyeColor,
        'mouthColor': mouthColor,
        'shirtColor': shirtColor,
        'pantsColor': pantsColor,
        'shoeColor': shoeColor,
        'accentColor': accentColor,
        'previewPath': previewPath,
        'imagePath': imagePath,
        'parts': parts,
        'imageScale': imageScale,
        'imageOffsetX': imageOffsetX,
        'imageOffsetY': imageOffsetY,
        'imported': imported,
        'animationCapable': animationCapable,
        'voiceProfile': voiceProfile,
        'createdAt': createdAt,
        'updatedAt': updatedAt,
        // Canonical character-package fields for renderer compatibility.
        'version': 1,
        'modelUri': 'procedural://character/$id',
        'rigType': 'humanoid',
        'canonicalRigVersion': 'Shanara Humanoid Rig v1',
        'previewUri': previewPath,
        'thumbnailUri': previewPath,
        'expressions': <String>['neutral', 'happy', 'sad', 'surprised'],
        'visemes': <String, String>{
          'A': 'viseme_A',
          'B': 'viseme_B',
          'C': 'viseme_C',
          'D': 'viseme_D',
          'E': 'viseme_E',
        },
        'animationClipIds': <String>[],
        'tags': <String>['procedural', 'cartoon', type],
        'license': <String, dynamic>{
          'source': 'local procedural generator',
          'licenseType': 'CC0',
          'attribution': 'Shanara AI Studio',
          'commercialUse': true,
        },
      };

  factory Character.fromJson(Map<String, dynamic> json) {
    return Character(
      id: json['id'] as String,
      name: json['name'] as String? ?? 'Unnamed',
      type: json['type'] as String? ?? json['characterType'] as String? ?? 'child',
      style: json['style'] as String? ?? 'cartoon',
      bodyType: json['bodyType'] as String? ?? 'average',
      faceShape: json['faceShape'] as String? ?? 'round',
      hairStyle: json['hairStyle'] as String? ?? 'short',
      eyeStyle: json['eyeStyle'] as String? ?? 'round',
      clothingStyle: json['clothingStyle'] as String? ?? 'casual',
      accessory: json['accessory'] as String? ?? 'none',
      skinColor: json['skinColor'] as String? ?? '#fde68a',
      hairColor: json['hairColor'] as String? ?? '#78350f',
      eyeColor: json['eyeColor'] as String? ?? '#111827',
      mouthColor: json['mouthColor'] as String? ?? '#7f1d1d',
      shirtColor: json['shirtColor'] as String? ?? '#6366f1',
      pantsColor: json['pantsColor'] as String? ?? '#1e40af',
      shoeColor: json['shoeColor'] as String? ?? '#111827',
      accentColor: json['accentColor'] as String? ?? '#f59e0b',
      previewPath: json['previewPath'] as String? ?? json['previewUri'] as String?,
      imagePath: json['imagePath'] as String?,
      parts: (json['parts'] as Map?)?.map((k, v) => MapEntry(k.toString(), v.toString())),
      imageScale: (json['imageScale'] as num?)?.toDouble() ?? 1.0,
      imageOffsetX: (json['imageOffsetX'] as num?)?.toDouble() ?? 0.0,
      imageOffsetY: (json['imageOffsetY'] as num?)?.toDouble() ?? 0.0,
      imported: json['imported'] as bool? ?? false,
      animationCapable: json['animationCapable'] as bool? ?? !(json['imported'] as bool? ?? false),
      voiceProfile: Map<String, dynamic>.from(json['voiceProfile'] as Map? ?? const <String, dynamic>{}),
      createdAt: json['createdAt'] as String?,
      updatedAt: json['updatedAt'] as String?,
    );
  }

  static String encode(Character character) => jsonEncode(character.toJson());

  static Character decode(String source) =>
      Character.fromJson(jsonDecode(source) as Map<String, dynamic>);
}