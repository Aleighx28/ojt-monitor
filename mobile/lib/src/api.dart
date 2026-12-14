import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

String describeApiError(dynamic body) {
  if (body is Map) {
    final detail = body['detail'];
    if (detail is String && detail.isNotEmpty) return detail;
    if (detail is List && detail.isNotEmpty) return detail.join(' ');
    final lines = <String>[];
    body.forEach((key, value) {
      if (value is List) {
        lines.add(value.map((item) => item.toString()).join(' '));
      } else if (value is String && value.isNotEmpty) {
        lines.add(value);
      }
    });
    if (lines.isNotEmpty) return lines.join('\n');
  }
  if (body is String && body.trim().isNotEmpty) return body;
  return 'The server rejected the request.';
}

class Session {
  /// Live Vercel API. Override locally with --dart-define=OJT_API_URL=...
  static const productionBaseUrl = 'https://ojt-monitor-api.vercel.app';
  static final defaultBaseUrl =
      const String.fromEnvironment('OJT_API_URL', defaultValue: '').isNotEmpty
      ? const String.fromEnvironment('OJT_API_URL')
      : productionBaseUrl;
  static const _storage = FlutterSecureStorage();
  static const _refreshKey = 'ojt_secure_refresh';
  String baseUrl = defaultBaseUrl;
  String? access;
  String? refresh;

  Future<void> load() async {
    final prefs = await SharedPreferences.getInstance();
    // Always use the baked-in API so users never enter a server address.
    baseUrl = defaultBaseUrl;
    await prefs.setString('ojt_base_url', baseUrl);
    if (prefs.containsKey('ojt_access')) await prefs.remove('ojt_access');
    if (prefs.containsKey('ojt_refresh')) await prefs.remove('ojt_refresh');
    if (isValidBaseUrl(baseUrl)) {
      refresh = await _storage.read(key: _refreshKey);
    }
  }

  static bool isValidBaseUrl(String value) {
    final uri = Uri.tryParse(value.trim());
    final requiresHttps =
        kReleaseMode &&
        !kIsWeb &&
        defaultTargetPlatform == TargetPlatform.android;
    return uri != null &&
        uri.host.isNotEmpty &&
        (uri.scheme == 'https' || (!requiresHttps && uri.scheme == 'http')) &&
        uri.userInfo.isEmpty &&
        !uri.hasQuery &&
        !uri.hasFragment &&
        (uri.path.isEmpty || uri.path == '/');
  }

  Future<void> saveBase(String value) async {
    if (!isValidBaseUrl(value)) {
      throw ApiException(
        'Enter the server address, such as https://ojt.example.com.',
      );
    }
    final address = value.trim().replaceAll(RegExp(r'/+$'), '');
    if (baseUrl != address) await clearAuth();
    baseUrl = address;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('ojt_base_url', baseUrl);
  }

  Future<void> saveTokens(String accessToken, String refreshToken) async {
    await _storage.write(key: _refreshKey, value: refreshToken);
    access = accessToken;
    refresh = refreshToken;
  }

  Future<void> clearAuth() async {
    access = null;
    refresh = null;
    await _storage.delete(key: _refreshKey);
  }
}

class UserAccount {
  const UserAccount({
    required this.fullName,
    required this.username,
    required this.role,
  });

  final String fullName;
  final String username;
  final String role;

  factory UserAccount.fromJson(Map<String, dynamic> json) {
    return UserAccount(
      fullName: (json['full_name'] ?? json['username'] ?? 'User').toString(),
      username: (json['username'] ?? '').toString(),
      role: (json['role'] ?? '').toString(),
    );
  }
}

class PlacementSummary {
  const PlacementSummary({
    required this.id,
    required this.studentName,
    required this.studentId,
    required this.course,
    required this.organization,
    required this.supervisor,
    required this.status,
    required this.startDate,
    required this.endDate,
    required this.requiredHours,
    required this.validatedHours,
    required this.remainingHours,
    required this.completion,
    required this.pendingAttendance,
    required this.pendingAccomplishments,
  });

  final int id;
  final String studentName;
  final String studentId;
  final String course;
  final String organization;
  final String supervisor;
  final String status;
  final String startDate;
  final String endDate;
  final String requiredHours;
  final String validatedHours;
  final String remainingHours;
  final double completion;
  final int pendingAttendance;
  final int pendingAccomplishments;

  bool get isActive => status == 'active';

  factory PlacementSummary.fromJson(Map<String, dynamic> json) {
    return PlacementSummary(
      id: json['id'] as int,
      studentName: (json['intern_name'] ?? '').toString(),
      studentId: (json['student_id'] ?? '').toString(),
      course: (json['course'] ?? '').toString(),
      organization: (json['organization_name'] ?? '').toString(),
      supervisor: (json['supervisor_name'] ?? '').toString(),
      status: (json['status'] ?? '').toString(),
      startDate: (json['start_date'] ?? '').toString(),
      endDate: (json['end_date'] ?? '').toString(),
      requiredHours: (json['required_hours'] ?? '0.00').toString(),
      validatedHours: (json['validated_hours'] ?? '0.00').toString(),
      remainingHours: (json['remaining_hours'] ?? '0.00').toString(),
      completion:
          double.tryParse((json['completion_percentage'] ?? '0').toString()) ??
          0,
      pendingAttendance:
          (json['pending_attendance_count'] as num?)?.toInt() ?? 0,
      pendingAccomplishments:
          (json['pending_accomplishment_count'] as num?)?.toInt() ?? 0,
    );
  }
}

class Api {
  Api(this.session, {this.onExpired});

  final Session session;
  final void Function()? onExpired;
  Future<void>? _refreshing;
  static const _timeout = Duration(seconds: 15);

  Future<UserAccount> login(String username, String password) async {
    final data = await _request(
      'POST',
      '/api/auth/token/',
      body: {'username': username, 'password': password},
      authenticated: false,
    );
    await session.saveTokens(
      data['access'] as String,
      data['refresh'] as String,
    );
    return me();
  }

  Future<UserAccount> me() async {
    final data = await _request('GET', '/api/auth/me/');
    return UserAccount.fromJson(data);
  }

  Future<void> revokeSession() async {
    final token = session.refresh;
    if (token == null) return;
    try {
      await _request(
        'POST',
        '/api/auth/logout/',
        body: {'refresh': token},
        authenticated: false,
      );
    } on ApiException catch (error) {
      if (error.statusCode != 401) rethrow;
    }
  }

  Future<List<PlacementSummary>> placements() async {
    final data = await _request('GET', '/api/placements/');
    return _maps(data).map(PlacementSummary.fromJson).toList();
  }

  Future<List<Map<String, dynamic>>> attendance({
    required int placementId,
  }) async {
    final data = await _request(
      'GET',
      '/api/attendance/?placement=$placementId',
    );
    return _maps(data);
  }

  Future<Map<String, dynamic>> submitAttendance(
    Map<String, dynamic> payload,
  ) async {
    return _request('POST', '/api/attendance/', body: payload);
  }

  Future<List<Map<String, dynamic>>> accomplishments({
    required int placementId,
  }) async {
    final data = await _request(
      'GET',
      '/api/accomplishments/?placement=$placementId',
    );
    return _maps(data);
  }

  Future<Map<String, dynamic>> submitAccomplishment(
    Map<String, dynamic> payload,
  ) async {
    return _request('POST', '/api/accomplishments/', body: payload);
  }

  Future<void> uploadAttachment(int accomplishmentId, String filePath) async {
    await _multipart(
      '/api/accomplishments/$accomplishmentId/attachments/',
      filePath,
    );
  }

  Future<void> validateAttendance(int id, String status, String remarks) async {
    await _request(
      'POST',
      '/api/attendance/$id/validate/',
      body: {'status': status, 'remarks': remarks},
    );
  }

  Future<void> validateAccomplishment(
    int id,
    String status,
    String remarks,
  ) async {
    await _request(
      'POST',
      '/api/accomplishments/$id/validate/',
      body: {'status': status, 'remarks': remarks},
    );
  }

  Future<List<Map<String, dynamic>>> evaluations({
    required int placementId,
  }) async {
    final data = await _request(
      'GET',
      '/api/evaluations/?placement=$placementId',
    );
    return _maps(data);
  }

  Future<void> submitEvaluation(Map<String, dynamic> payload) async {
    await _request('POST', '/api/evaluations/', body: payload);
  }

  List<Map<String, dynamic>> _maps(dynamic data) {
    final source = data is Map && data['results'] is List
        ? data['results'] as List
        : data;
    if (source is! List) return [];
    return source
        .whereType<Map>()
        .map((item) => Map<String, dynamic>.from(item))
        .toList();
  }

  Future<Map<String, dynamic>> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
    bool authenticated = true,
  }) async {
    Future<http.Response> send() {
      final headers = <String, String>{'Content-Type': 'application/json'};
      if (authenticated && session.access != null) {
        headers['Authorization'] = 'Bearer ${session.access}';
      }
      final uri = Uri.parse('${session.baseUrl}$path');
      final encoded = body == null ? null : jsonEncode(body);
      switch (method) {
        case 'POST':
          return http.post(uri, headers: headers, body: encoded);
        case 'PATCH':
          return http.patch(uri, headers: headers, body: encoded);
        case 'GET':
          return http.get(uri, headers: headers);
        default:
          throw ApiException('Unsupported request.');
      }
    }

    final response = await _send(send, authenticated: authenticated);
    final decoded = _decode(response);
    if (response.statusCode >= 400) {
      throw ApiException(
        describeApiError(decoded),
        statusCode: response.statusCode,
      );
    }
    if (decoded is Map<String, dynamic>) return decoded;
    if (decoded is Map) return Map<String, dynamic>.from(decoded);
    if (decoded is List) return {'results': decoded};
    throw ApiException('The server returned an unexpected response.');
  }

  Future<void> _multipart(String path, String filePath) async {
    final response = await _send(() async {
      final request = http.MultipartRequest(
        'POST',
        Uri.parse('${session.baseUrl}$path'),
      );
      request.headers['Authorization'] = 'Bearer ${session.access}';
      request.files.add(await http.MultipartFile.fromPath('file', filePath));
      return http.Response.fromStream(await request.send());
    });
    if (response.statusCode >= 400) {
      throw ApiException(
        describeApiError(_decode(response)),
        statusCode: response.statusCode,
      );
    }
  }

  Future<http.Response> _send(
    Future<http.Response> Function() send, {
    bool authenticated = true,
  }) async {
    try {
      final refreshToken = session.refresh;
      if (authenticated && session.access == null) await _renew();
      final accessToken = session.access;
      var response = await send().timeout(_timeout);
      if (authenticated &&
          response.statusCode == 401 &&
          refreshToken == session.refresh &&
          refreshToken != null) {
        if (accessToken == session.access) await _renew();
        response = await send().timeout(_timeout);
        if (response.statusCode == 401 && refreshToken == session.refresh) {
          await _expire();
        }
      }
      return response;
    } on http.ClientException {
      throw ApiException(
        'Cannot connect to the server. Check your connection and try again.',
      );
    } on TimeoutException {
      throw ApiException('The server took too long to respond. Try again.');
    }
  }

  Future<void> _renew() async {
    final pending = _refreshing;
    if (pending != null) return pending;
    final operation = _refresh();
    _refreshing = operation;
    try {
      await operation;
    } finally {
      _refreshing = null;
    }
  }

  Future<void> _refresh() async {
    final token = session.refresh;
    if (token == null) {
      throw ApiException('Please sign in again.', statusCode: 401);
    }
    final response = await http
        .post(
          Uri.parse('${session.baseUrl}/api/auth/token/refresh/'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'refresh': token}),
        )
        .timeout(_timeout);
    if (token != session.refresh) {
      throw ApiException('Please sign in again.', statusCode: 401);
    }
    if (response.statusCode == 401 || response.statusCode == 403) {
      await _expire();
    }
    final payload = _decode(response);
    if (response.statusCode != 200 ||
        payload is! Map ||
        payload['access'] is! String) {
      throw ApiException('Could not refresh your session. Try again.');
    }
    session.access = payload['access'] as String;
  }

  Future<Never> _expire() async {
    await session.clearAuth();
    onExpired?.call();
    throw ApiException(
      'Your session expired. Please sign in again.',
      statusCode: 401,
    );
  }

  dynamic _decode(http.Response response) {
    if (response.body.isEmpty) return null;
    try {
      return jsonDecode(response.body);
    } catch (_) {
      return null;
    }
  }
}
