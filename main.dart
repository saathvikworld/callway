import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'services/location_service.dart';
import 'state/app_state.dart';
import 'theme/app_theme.dart';
import 'screens/splash_screen.dart';
import 'screens/auth_screen.dart';
import 'screens/home_dashboard_screen.dart';
import 'screens/add_task_screen.dart';
import 'screens/personal_tasks_screen.dart';
import 'screens/family_tasks_screen.dart';
import 'screens/shop_map_screen.dart';
import 'screens/shop_timings_screen.dart';
import 'screens/journey_monitor_screen.dart';
import 'screens/route_change_alert_screen.dart';
import 'screens/ai_voice_call_screen.dart';
import 'screens/task_completion_screen.dart';
import 'screens/reminder_history_screen.dart';
import 'screens/settings_privacy_screen.dart';
import 'screens/street_discovery_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await LocationService.initializeBackgroundService();
  runApp(
    ChangeNotifierProvider(
      create: (_) => AppState(),
      child: const AiCallingAgentApp(),
    ),
  );
}

class AiCallingAgentApp extends StatelessWidget {
  const AiCallingAgentApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Callway',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme(),
      darkTheme: AppTheme.darkTheme(),
      themeMode: ThemeMode.system,
      initialRoute: '/',
      routes: {
        '/': (_) => const SplashScreen(),
        '/auth': (_) => const AuthScreen(),
        '/home': (_) => const HomeDashboardScreen(),
        '/add-task': (_) => const AddTaskScreen(),
        '/personal-tasks': (_) => const PersonalTasksScreen(),
        '/family-tasks': (_) => const FamilyTasksScreen(),
        '/shop-map': (_) => const ShopMapScreen(),
        '/streets': (_) => const StreetDiscoveryScreen(),
        '/shop-timings': (_) => const ShopTimingsScreen(),
        '/journey': (_) => const JourneyMonitorScreen(),
        '/route-alert': (_) => const RouteChangeAlertScreen(),
        '/ai-call': (_) => const AiVoiceCallScreen(),
        '/completion': (_) => const TaskCompletionScreen(),
        '/history': (_) => const ReminderHistoryScreen(),
        '/settings': (_) => const SettingsPrivacyScreen(),
      },
    );
  }
}
