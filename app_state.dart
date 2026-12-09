import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/models.dart';
import '../services/api_service.dart';
import '../services/location_service.dart';
import '../services/voice_agent_service.dart';

class AppState extends ChangeNotifier {
  final ApiService api = ApiService();
  final VoiceAgentService voice = VoiceAgentService();

  AppUser? user;
  List<ShopModel> shops = [];
  List<TaskModel> tasks = [];
  List<Map<String, dynamic>> routes = [];
  Map<String, dynamic>? family;
  List<Map<String, dynamic>> reminders = [];

  TriggeredAlertModel? activeAlert;
  TriggeredAlertModel? latestRouteAlert;
  List<StreetDiscoveryModel> streets = [];
  StreetDiscoveryModel? activeStreetDiscovery;
  List<Map<String, dynamic>> streetPurchases = [];
  bool isTrackingGps = false;
  double? lastDeviationM;
  bool isOffRoute = false;
  int offRouteStreak = 0;

  Future<bool> tryRestoreSession() async {
    final prefs = await SharedPreferences.getInstance();
    final savedToken = prefs.getString('auth_token');
    if (savedToken == null || savedToken.isEmpty) return false;
    api.token = savedToken;
    try {
      await refreshAll();
      return true;
    } catch (_) {
      api.token = null;
      await prefs.remove('auth_token');
      return false;
    }
  }

  Future<void> login(String email, String password) async {
    final res = await api.post('/api/auth/login', {'email': email, 'password': password});
    await _saveToken(res['access_token']);
    await refreshAll();
  }

  Future<void> register(String name, String email, String password, String role) async {
    final res = await api.post('/api/auth/register', {
      'name': name,
      'email': email,
      'password': password,
      'family_role': role,
    });
    await _saveToken(res['access_token']);
    await refreshAll();
  }

  Future<void> _saveToken(String token) async {
    api.token = token;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('auth_token', token);
  }

  Future<void> logout() async {
    api.token = null;
    user = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('auth_token');
    notifyListeners();
  }

  Future<void> refreshAll() async {
    final me = await api.get('/api/auth/me');
    user = AppUser.fromJson(me);
    final shopsJson = await api.get('/api/shops') as List;
    shops = shopsJson.map((e) => ShopModel.fromJson(e)).toList();

    final tasksJson = await api.get('/api/tasks') as List;
    tasks = tasksJson.map((e) => TaskModel.fromJson(e)).toList();

    routes = List<Map<String, dynamic>>.from(await api.get('/api/routes'));
    final famRes = await api.get('/api/family');
    family = famRes['family'];
    reminders = List<Map<String, dynamic>>.from(await api.get('/api/journey/reminders'));
    final streetsJson = await api.get('/api/streets') as List;
    streets = streetsJson.map((e) => StreetDiscoveryModel.fromJson(e)).toList();
    streetPurchases = List<Map<String, dynamic>>.from(await api.get('/api/streets/purchases'));
    notifyListeners();
  }

  Future<void> createTask({
    required String title,
    required List<String> items,
    required String shopId,
    required int reminderDistanceM,
    String? assignedTo,
    String notes = '',
  }) async {
    await api.post('/api/tasks', {
      'title': title,
      'items': items,
      'shop_id': shopId,
      'assigned_to': assignedTo ?? user?.id,
      'reminder_distance_m': reminderDistanceM,
      'notes': notes,
    });
    await refreshAll();
  }

  Future<void> toggleTaskStatus(String taskId, String status) async {
    await api.patch('/api/tasks/$taskId', {'status': status});
    await refreshAll();
  }

  Future<void> deleteTask(String taskId) async {
    await api.delete('/api/tasks/$taskId');
    await refreshAll();
  }

  Future<void> createShop({
    required String name,
    required String category,
    required String address,
    required double lat,
    required double lng,
    required bool timingsKnown,
  }) async {
    await api.post('/api/shops', {
      'name': name,
      'category': category,
      'address': address,
      'latitude': lat,
      'longitude': lng,
      'timings_known': timingsKnown,
    });
    await refreshAll();
  }

  Future<void> updateShopTimings(
    String shopId,
    bool timingsKnown,
    Map<String, dynamic> weeklyHours,
    List<String> closedDays,
  ) async {
    await api.put('/api/shops/$shopId/timings', {
      'timings_known': timingsKnown,
      'weekly_hours': weeklyHours,
      'closed_days': closedDays,
    });
    await refreshAll();
  }

  Future<void> createFamily(String name) async {
    await api.post('/api/family/create', {'name': name});
    await refreshAll();
  }

  Future<void> joinFamily(String inviteCode) async {
    await api.post('/api/family/join', {'invite_code': inviteCode});
    await refreshAll();
  }

  Future<void> savePermissions(PermissionSettings perms) async {
    final res = await api.put('/api/auth/permissions', perms.toJson());
    user = AppUser.fromJson(res);
    notifyListeners();
  }

  Future<void> sendTelemetry(double lat, double lng, double speedMps, {String? simulatedIso}) async {
    final res = await api.post('/api/journey/telemetry', {
      'latitude': lat,
      'longitude': lng,
      'speed_mps': speedMps,
      'current_time_iso': simulatedIso ?? DateTime.now().toIso8601String(),
    });
    lastDeviationM = (res['route_deviation_m'] as num?)?.toDouble();
    isOffRoute = res['is_off_route'] ?? false;
    offRouteStreak = res['off_route_streak'] ?? 0;

    final alertsJson = List<Map<String, dynamic>>.from(res['alerts'] ?? []);
    final streetJson = List<Map<String, dynamic>>.from(res['street_discoveries'] ?? []);
    if (streetJson.isNotEmpty) {
      activeStreetDiscovery = StreetDiscoveryModel.fromJson(streetJson.first);
      if (alertsJson.isEmpty && (user?.permissions.voiceCallsEnabled ?? true)) {
        await voice.speakReminder(activeStreetDiscovery!.spokenMessage);
      }
    }
    if (alertsJson.isNotEmpty) {
      activeAlert = TriggeredAlertModel.fromJson(alertsJson.first);
      if (activeAlert!.reminderType == 'route_changed') {
        latestRouteAlert = activeAlert;
      }
      if (user?.permissions.voiceCallsEnabled ?? true) {
        await voice.speakReminder(activeAlert!.spokenMessage);
      }
      await refreshAll();
    } else {
      notifyListeners();
    }
  }

  Future<void> buyStreetItems({
    required String streetId,
    required String shopId,
    required List<String> selectedItems,
    bool createTask = false,
  }) async {
    await api.post('/api/streets/purchase', {
      'street_id': streetId,
      'shop_id': shopId,
      'selected_items': selectedItems,
      'create_task': createTask,
    });
    await refreshAll();
  }

  Future<void> acknowledgeAlert(String reminderId, String statusVal, bool markDone) async {
    await api.post('/api/journey/reminders/$reminderId/acknowledge', {
      'acknowledgement_status': statusVal,
      'mark_task_completed': markDone,
    });
    await voice.stop();
    await refreshAll();
  }

  Future<void> startLiveTracking() async {
    final ok = await LocationService.requestLocationPermissions();
    if (!ok) throw Exception('Location permission is required for GPS reminders.');
    isTrackingGps = true;
    notifyListeners();
    LocationService.livePositionStream().listen((Position pos) {
      if (isTrackingGps) {
        sendTelemetry(pos.latitude, pos.longitude, pos.speed < 0 ? 0.0 : pos.speed);
      }
    });
  }

  void stopLiveTracking() {
    isTrackingGps = false;
    notifyListeners();
  }
}
