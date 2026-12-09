import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiService {
  // Android emulator uses 10.0.2.2 to reach host localhost:8000.
  // Override via --dart-define=API_BASE_URL=https://your-server.example.com
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );

  String? token;

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (token != null && token!.isNotEmpty) 'Authorization': 'Bearer $token',
      };

  Future<dynamic> get(String path) async {
    final resp = await http.get(Uri.parse('$baseUrl$path'), headers: _headers);
    return _decode(resp);
  }

  Future<dynamic> post(String path, Map<String, dynamic> body) async {
    final resp = await http.post(
      Uri.parse('$baseUrl$path'),
      headers: _headers,
      body: jsonEncode(body),
    );
    return _decode(resp);
  }

  Future<dynamic> put(String path, Map<String, dynamic> body) async {
    final resp = await http.put(
      Uri.parse('$baseUrl$path'),
      headers: _headers,
      body: jsonEncode(body),
    );
    return _decode(resp);
  }

  Future<dynamic> patch(String path, Map<String, dynamic> body) async {
    final resp = await http.patch(
      Uri.parse('$baseUrl$path'),
      headers: _headers,
      body: jsonEncode(body),
    );
    return _decode(resp);
  }

  Future<void> delete(String path) async {
    final resp = await http.delete(Uri.parse('$baseUrl$path'), headers: _headers);
    if (resp.statusCode >= 400) {
      throw Exception('Delete failed (${resp.statusCode}): ${resp.body}');
    }
  }

  dynamic _decode(http.Response resp) {
    if (resp.statusCode == 204) return null;
    final data = resp.body.isEmpty ? {} : jsonDecode(resp.body);
    if (resp.statusCode >= 400) {
      final detail = data is Map ? (data['detail'] ?? resp.body) : resp.body;
      throw Exception(detail.toString());
    }
    return data;
  }
}
