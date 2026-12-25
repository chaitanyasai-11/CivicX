import 'dart:ui';

import 'package:flutter/material.dart';

import '../core/theme/app_theme.dart';
import '../models/complaint_model.dart';

class AuthenticityBadge extends StatelessWidget {
  final AuthenticityResultModel authenticity;

  const AuthenticityBadge({super.key, required this.authenticity});

  @override
  Widget build(BuildContext context) {
    final isVerified = authenticity.verdict == 'verified';
    final isRejected = authenticity.verdict == 'rejected';
    final statusLabel = isVerified
        ? 'Verified Live Evidence'
        : isRejected
            ? 'Flagged — Possible Spoof'
            : 'Needs Review';
    final statusColor = isVerified
        ? AppTheme.secondaryGreen
        : isRejected
            ? AppTheme.dangerRed
            : AppTheme.accentAmber;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.borderLight),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Evidence Authenticity',
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                            color: AppTheme.inkMuted,
                            fontWeight: FontWeight.w600,
                          ),
                    ),
                    const SizedBox(height: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      decoration: BoxDecoration(
                        color: statusColor.withValues(alpha: 0.10),
                        borderRadius: BorderRadius.circular(999),
                        border: Border.all(color: statusColor.withValues(alpha: 0.35)),
                      ),
                      child: Text(
                        statusLabel,
                        style: TextStyle(color: statusColor, fontSize: 12, fontWeight: FontWeight.w700),
                      ),
                    ),
                  ],
                ),
              ),
              Text(
                '${authenticity.score}/100',
                style: const TextStyle(
                  color: AppTheme.inkPrimary,
                  fontSize: 24,
                  fontWeight: FontWeight.w800,
                  fontFeatures: [FontFeature.tabularFigures()],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _chip('AI-Gen Check: ${_riskLabel(authenticity.aiGeneratedRisk)}'),
              _chip('Screen Recapture: ${_riskLabel(authenticity.screenRecaptureRisk)}'),
              _chip('GPS Match: ${_gpsLabel(authenticity.locationMismatchKm)}'),
            ],
          ),
          if (authenticity.riskFlags.isNotEmpty) ...[
            const SizedBox(height: 12),
            ...authenticity.riskFlags.map(
              (flag) => Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text('• $flag', style: const TextStyle(fontSize: 12, color: AppTheme.inkMuted)),
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _chip(String label) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(
          color: AppTheme.backgroundSlate,
          borderRadius: BorderRadius.circular(999),
          border: Border.all(color: AppTheme.borderLight),
        ),
        child: Text(
          label,
          style: const TextStyle(fontSize: 11, color: AppTheme.inkPrimary, fontWeight: FontWeight.w600),
        ),
      );

  String _riskLabel(String risk) {
    if (risk == 'high') return 'High';
    if (risk == 'medium') return 'Review';
    return 'Low';
  }

  String _gpsLabel(double? mismatch) {
    if (mismatch == null) return 'No EXIF';
    if (mismatch > 2) return 'Mismatch';
    if (mismatch > 0.2) return 'Review';
    return 'Matched';
  }
}
