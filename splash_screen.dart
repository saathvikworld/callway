import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    _bootstrap();
  }

  Future<void> _bootstrap() async {
    await Future.delayed(const Duration(milliseconds: 900));
    if (!mounted) return;
    final ok = await context.read<AppState>().tryRestoreSession();
    if (!mounted) return;
    Navigator.pushReplacementNamed(context, ok ? '/home' : '/auth');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.deepNavy,
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(28),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Container(
                width: 92,
                height: 92,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(26),
                  gradient: const LinearGradient(
                    colors: [AppTheme.electricBlue, AppTheme.cyanAccent],
                  ),
                ),
                child: const Icon(Icons.phone_in_talk_rounded, size: 44, color: AppTheme.deepNavy),
              ),
              const SizedBox(height: 24),
              const Text(
                'Callway',
                style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold, color: AppTheme.textWhite),
              ),
              const SizedBox(height: 8),
              const Text(
                'Never Miss a Task. Never Miss a Stop.',
                style: TextStyle(fontSize: 14, color: AppTheme.cyanAccent, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 28),
              const CircularProgressIndicator(color: AppTheme.cyanAccent),
            ],
          ),
        ),
      ),
    );
  }
}
