import 'package:flutter/services.dart';

class ShareService {
  static const MethodChannel _channel = MethodChannel('shanara/share');

  static Future<bool> shareFile(String path, {String mimeType = 'video/mp4'}) async {
    final result = await _channel.invokeMethod<bool>('shareFile', <String, dynamic>{
      'path': path,
      'mimeType': mimeType,
    });
    return result ?? false;
  }
}