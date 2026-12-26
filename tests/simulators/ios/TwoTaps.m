#import <XCTest/XCTest.h>
#import "TwoTaps.h"

// XCTest's own parts, as WebDriverAgent uses them; doubleTap() leaves no say in the times
@interface NSObject (XCTestInside)
- (id)initForTouchAtPoint:(CGPoint)point offset:(double)offset;
- (void)liftUpAtOffset:(double)offset;
- (id)initWithName:(NSString *)name interfaceOrientation:(long long)orientation;
- (void)addPointerEventPath:(id)path;
- (id)eventSynthesizer;
- (void)synthesizeEvent:(id)record completion:(void (^)(BOOL, NSError *))completion;
@end

@implementation TwoTaps
+ (NSString *)at:(CGPoint)p down:(double)down gap:(double)gap {
  id record = [[NSClassFromString(@"XCSynthesizedEventRecord") alloc] initWithName:@"two taps" interfaceOrientation:1];
  for (int i = 0; i < 2; i++) {
    double t = i * (down + gap);
    id path = [[NSClassFromString(@"XCPointerEventPath") alloc] initForTouchAtPoint:p offset:t];
    [path liftUpAtOffset:t + down];
    [record addPointerEventPath:path];
  }
  __block NSString *said = nil;
  [[(id)XCUIDevice.sharedDevice eventSynthesizer] synthesizeEvent:record completion:^(BOOL ok, NSError *e) { said = e ? e.description : @"done"; }];
  for (int i = 0; i < 200 && !said; i++) [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05]];
  return said ?: @"no answer";
}
@end
