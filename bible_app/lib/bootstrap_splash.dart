import 'package:flutter/material.dart';

/// Экран до окончания [AppProvider.initializeApp] — тот же фон и лого, что нативный splash Android.
class BootstrapSplash extends StatelessWidget {
  const BootstrapSplash({super.key});

  static const _bg = Color(0xFFE1F5FE);

  @override
  Widget build(BuildContext context) {
    final mq = MediaQuery.maybeOf(context);
    final cacheSide = ((mq?.devicePixelRatio ?? 1.0) * 96).round();
    return Scaffold(
      backgroundColor: _bg,
      body: SafeArea(
        child: Center(
          child: SizedBox.square(
            dimension: 96,
            child: Image.asset(
              'assets/branding/launch_logo.png',
              fit: BoxFit.contain,
              cacheWidth: cacheSide,
              cacheHeight: cacheSide,
              filterQuality: FilterQuality.medium,
            ),
          ),
        ),
      ),
    );
  }
}
