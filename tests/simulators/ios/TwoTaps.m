#import <XCTest/XCTest.h>
#import "TwoTaps.h"

// XCTest's own parts, as WebDriverAgent uses them: tap() twice takes about a second, because it waits for the app to rest
@interface NSObject (XCTestInside)
- (id)initForTouchAtPoint:(CGPoint)point offset:(double)offset;
- (void)liftUpAtOffset:(double)offset;
- (id)initWithName:(NSString *)name interfaceOrientation:(long long)orientation;
- (void)addPointerEventPath:(id)path;
- (id)eventSynthesizer;
- (void)synthesizeEvent:(id)record completion:(void (^)(BOOL, NSError *))completion;
@end

@implementation TwoTaps
+ (void)at:(CGPoint)p {
  for (int i = 0; i < 2; i++) {
    id path = [[NSClassFromString(@"XCPointerEventPath") alloc] initForTouchAtPoint:p offset:0];
    [path liftUpAtOffset:0.03];
    id record = [[NSClassFromString(@"XCSynthesizedEventRecord") alloc] initWithName:@"touch" interfaceOrientation:1];
    [record addPointerEventPath:path];
    __block BOOL done = NO;
    [[(id)XCUIDevice.sharedDevice eventSynthesizer] synthesizeEvent:record completion:^(BOOL ok, NSError *e) { if (e) NSLog(@"touch: %@", e); done = YES; }];
    for (int n = 0; n < 1000 && !done; n++) [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.005]];
  }
}
@end
