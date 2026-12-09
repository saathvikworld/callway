import 'dart:async';
import 'dart:ui';
import 'package:flutter_background_service/flutter_background_service.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:geolocator/geolocator.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'api_service.dart';

class LocationService {
  static const String _notifChannelId = 'ai_calling_agent_gps_channel';
  static final FlutterLocalNotificationsPlugin _notifications =
      FlutterLocalNotificationsPlugin();

  static Future<bool> requestLocationPermissions() async {
    final fg = await Permission.locationWhenInUse.request();
    if (!fg.isGranted) return false;
    // Android 10+ requires separate background location grant for locked-screen geofencing.
    await Permission.locationAlways.request();
    await Permission.notification.request();
    return true;
  }

  static Future<void> initializeBackgroundService() async {
    final service = FlutterBackgroundService();

    const androidChannel = AndroidNotificationChannel(
      _notifChannelId,
      'Callway Journey Monitor',
      description: 'Monitors commute GPS to alert you before passing a shop or changing route.',
      importance: Importance.low,
    );

    await _notifications
        .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
        ?.createNotificationChannel(androidChannel);

    await service.configure(
      androidConfiguration: AndroidConfiguration(
        onStart: onBackgroundStart,
        autoStart: false,
        isForegroundMode: true,
        notificationChannelId: _notifChannelId,
        initialNotificationTitle: 'Callway Active',
        initialNotificationContent: 'Monitoring your route for pending stops',
        foregroundServiceNotificationId: 888,
      ),
      iosConfiguration: IosConfiguration(autoStart: false),
    );
  }

  static Stream<Position> livePositionStream() {
    return Geolocator.getPositionStream(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: 25,
      ),
    );
  }

  @pragma('vm:entry-point')
  static void onBackgroundStart(ServiceInstance service) async {
    DartPluginRegistrant.ensureInitialized();
    final prefs = await SharedPreferences.getInstance();
    final api = ApiService()..token = prefs.getString('auth_token');

    Timer.periodic(const Duration(seconds: 15), (timer) async {
      if (api.token == null || api.token!.isEmpty) return;
      try {
        final pos = await Geolocator.getCurrentPosition(
          locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
        );
        final res = await api.post('/api/journey/telemetry', {
          'latitude': pos.latitude,
          'longitude': pos.longitude,
          'speed_mps': pos.speed < 0 ? 0.0 : pos.speed,
          'current_time_iso': DateTime.now().toIso8601String(),
        });
        service.invoke('telemetry_result', res);
      } catch (_) {}
    });

    service.on('stopService').listen((event) {
      service.stopSelf();
    });
  }
}
